from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from auth_api.views._helpers import revoke_all_refresh_tokens
from boards_api.models import Board, BoardMember
from teams_api.models import Team, TeamMember

if TYPE_CHECKING:
    from auth_api.models import User

logger = logging.getLogger(__name__)


def co_member_ids(user: User):
    # Subqueries instead of joins: OR-ing joins over several to-many relations multiplies rows.
    own_team_ids = TeamMember.objects.filter(user=user).values("team_id")
    board_ids = list(
        Board.objects.filter(
            Q(created_by=user)
            | Q(pk__in=BoardMember.objects.filter(user=user).values("board_id"))
            | Q(team__in=own_team_ids)
            | Q(team__created_by=user)
        ).values_list("pk", flat=True)
    )
    # A team board is shared with its whole team, so the team of a shared board counts as shared too.
    team_ids = list(
        Team.objects.filter(
            Q(created_by=user)
            | Q(pk__in=own_team_ids)
            | Q(pk__in=Board.objects.filter(pk__in=board_ids).values("team_id"))
        ).values_list("pk", flat=True)
    )
    board_owner_ids = Board.objects.filter(pk__in=board_ids).values_list("created_by_id", flat=True)
    board_member_ids = BoardMember.objects.filter(board_id__in=board_ids).values_list("user_id", flat=True)
    team_owner_ids = Team.objects.filter(pk__in=team_ids).values_list("created_by_id", flat=True)
    team_member_ids = TeamMember.objects.filter(team_id__in=team_ids).values_list("user_id", flat=True)
    return (
        get_user_model().objects.filter(
            Q(pk__in=board_owner_ids)
            | Q(pk__in=board_member_ids)
            | Q(pk__in=team_owner_ids)
            | Q(pk__in=team_member_ids)
        )
        .exclude(pk=user.pk)
        .values_list("pk", flat=True)
        .distinct()
    )


# Inviting by email only finds people the inviter already shares a board or team with,
# so the answer cannot reveal whether an address is registered (ADR 0009). The inviter
# stays findable so self-invites keep their specific answers.
def invitable_users(inviter: User):
    users = get_user_model().objects.filter(Q(pk__in=co_member_ids(inviter)) | Q(pk=inviter.pk))
    if inviter.is_guest:
        users = users.filter(is_guest=True)
    return users


def delete_account(user: User) -> None:
    with transaction.atomic():
        for board in Board.objects.select_for_update().filter(created_by=user):
            successor = (
                BoardMember.objects.select_for_update()
                .filter(board=board)
                .order_by("invited_at")
                .first()
            )
            if successor:
                board.created_by = successor.user
                board.save(update_fields=["created_by"])
                successor.delete()
            else:
                board.title = f"[Deleted User] {board.title}"
                board.save(update_fields=["title"])
        BoardMember.objects.filter(user=user).delete()

        for team in Team.objects.select_for_update().filter(created_by=user):
            successor = TeamMember.objects.filter(team=team).order_by("joined_at").first()
            if successor:
                team.created_by = successor.user
                team.save(update_fields=["created_by"])
                successor.delete()
            else:
                team.delete()
        TeamMember.objects.filter(user=user).delete()

        anon_id = uuid.uuid4().hex[:8]
        user.email = f"deleted-{anon_id}@anonymized.local"
        user.first_name = "Deleted"
        user.last_name = "User"
        user.is_active = False
        user.set_unusable_password()
        user.totp_secret = ""
        if user.avatar:
            try:
                user.avatar.delete(save=False)
            except Exception:
                logger.warning("Failed to delete avatar file for user %s", user.pk)
        user.save()

    revoke_all_refresh_tokens(user)
