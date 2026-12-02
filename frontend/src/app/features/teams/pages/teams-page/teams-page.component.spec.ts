import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { TranslateModule } from '@ngx-translate/core';
import { throwError } from 'rxjs';
import { TeamsApiService } from '../../../../core/teams/teams-api.service';
import { ToastService } from '../../../../shared/services/toast.service';
import { TeamsPageComponent } from './teams-page.component';

describe('TeamsPageComponent', () => {
  let api: jasmine.SpyObj<TeamsApiService>;
  let toast: jasmine.SpyObj<ToastService>;

  beforeEach(() => {
    api = jasmine.createSpyObj('TeamsApiService', ['inviteMember']);
    toast = jasmine.createSpyObj('ToastService', ['show']);
    TestBed.configureTestingModule({
      imports: [TeamsPageComponent, TranslateModule.forRoot()],
      providers: [
        { provide: TeamsApiService, useValue: api },
        { provide: ToastService, useValue: toast },
      ],
    });
  });

  function inviteFailingWith(error: object): void {
    api.inviteMember.and.returnValue(throwError(() => new HttpErrorResponse({ status: 404, error })));
    const component = TestBed.createComponent(TeamsPageComponent).componentInstance;
    component.expandedTeamId.set(1);
    component.inviteEmail = 'someone@example.com';
    component.inviteMember();
  }

  it('should point to the board invite link when the address is unknown', () => {
    inviteFailingWith({ detail: 'No known person.', code: 'unknown_invitee' });
    expect(toast.show).toHaveBeenCalledWith('TEAMS.UNKNOWN_INVITEE', 'error');
  });

  it('should show the server message for other invite errors', () => {
    inviteFailingWith({ detail: 'Permission denied.' });
    expect(toast.show).toHaveBeenCalledWith('Permission denied.', 'error');
  });
});
