# ADR 0009: Inviting by email only finds people the inviter already knows

Status: Accepted  
Date: 2026-12-02  
Related commits: `74ff383`, `b5c085d`

## Context

Board admins and team admins can add people by email. Until now the API
searched all accounts. A registered address got `201` with the person's
name and avatar, an unknown address got `404 "No user found with that
email."`. Every logged-in user can create a board and is its admin, so
anyone could check whether an address has an account, and whose account
it is. The only limit was the general throttle of 1000 requests per hour.

Registration and password reset already hide whether an account exists
(same answer, padded response time). The invite endpoints undid that
protection. ADR 0002 hides objects outside a user's reach, but it did not
cover lookups by email.

## Decision

- Inviting by email, for boards and teams, only finds people the inviter
  already knows. Known means: they share at least one board or one team.
- "Share a board" uses the same reach as the board lists: owner, board
  member, member or owner of the board's team. The team of a shared team
  board counts as a shared team.
- For everyone else the API answers exactly like for an address that is
  not registered: `404` with the same body, including
  `"code": "unknown_invitee"`. Both cases run the same queries.
- The message tells the inviter what to do instead. Boards point to the
  invite link, teams to inviting the person to a board with its invite
  link first. The frontend shows a translated hint when it sees the code.
- Guests still only reach other guest accounts.
- The rule lives in `co_member_ids` and `invitable_users` in
  `backend/users_api/services.py`. `co_member_ids` was `_co_member_ids` in
  `users_api/views.py` and only counted boards. The user list and user
  detail use the same function, so there is one definition of "known".
  Where ADR 0002 says a user "shares no board" with the actor, this now
  means "shares no board and no team".

## Consequences

- An invite no longer reveals whether an address is registered, or whose
  account it is.
- New people join a board through the invite link the inviter shares.
  Inviting by email only works for people one already works with.
- The inviter cannot tell a typo from an unknown person.
- The user list and user detail now also show people who share a team or
  reach a shared board through its team. Before, they only showed owners
  and direct members of shared boards.
- Superusers have no exception. They get the same answer as everyone else.
  Where the Django admin is enabled (`DEBUG` or `DJANGO_ADMIN_ENABLED`),
  they can still add members there.
- Teams have no invite link. A person who shares no board or team with the
  team admin must join a board through its invite link first. A team
  invite link is a possible later feature.

## Alternatives considered

- **Pending invitation that the invitee accepts:** every address gets the
  same answer, the lookup and the mail run in a background task, and the
  invitee accepts by link. This closes the leak completely and asks the
  invitee for consent. Rejected for now: it needs a new model, a
  migration, an accept endpoint, expiry, mail templates and frontend work
  for boards and teams, and mails to unregistered addresses would need
  protection against spam.
- **Only throttle the invite endpoints:** almost no work and no change for
  the inviter. Rejected: checking a single address still works, including
  the name. It only slows down mass checks.
- **Same answer, but still add the member right away:** does not work. The
  new member shows up in the member list, so the leak stays.
