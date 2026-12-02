import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslateModule } from '@ngx-translate/core';
import { throwError } from 'rxjs';
import { Board, BoardsApiService } from '../../../../core/boards/boards-api.service';
import { BoardsPageComponent } from './boards-page.component';

describe('BoardsPageComponent', () => {
  let api: jasmine.SpyObj<BoardsApiService>;

  beforeEach(() => {
    api = jasmine.createSpyObj('BoardsApiService', ['inviteMember']);
    TestBed.configureTestingModule({
      imports: [BoardsPageComponent, TranslateModule.forRoot()],
      providers: [provideRouter([]), { provide: BoardsApiService, useValue: api }],
    });
  });

  function inviteFailingWith(error: object): string {
    api.inviteMember.and.returnValue(throwError(() => new HttpErrorResponse({ status: 404, error })));
    const component = TestBed.createComponent(BoardsPageComponent).componentInstance;
    component.managingBoard.set({ id: 1 } as Board);
    component.inviteEmail.set('someone@example.com');
    component.invite();
    return component.inviteError();
  }

  it('should point to the invite link when the address is unknown', () => {
    expect(inviteFailingWith({ detail: 'No known person.', code: 'unknown_invitee' })).toBe('BOARDS.UNKNOWN_INVITEE');
  });

  it('should show the server message for other invite errors', () => {
    expect(inviteFailingWith({ detail: 'User is already a member.' })).toBe('User is already a member.');
  });
});
