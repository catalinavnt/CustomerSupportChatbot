import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { Chat } from './chat';
import { API_BASE_URL } from '../api-config';

describe('Chat', () => {
  let fixture: ComponentFixture<Chat>;
  let http: HttpTestingController;
  const guestSessionId = '00000000-0000-4000-8000-000000000001';

  beforeEach(async () => {
    sessionStorage.clear();
    sessionStorage.setItem('guest_session_id', guestSessionId);

    await TestBed.configureTestingModule({
      imports: [Chat],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: API_BASE_URL, useValue: 'http://localhost:8000' },
      ],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(Chat);
    fixture.detectChanges();

    fixture.componentInstance.toggleChat();
    fixture.detectChanges();
  });

  afterEach(() => {
    http.verify();
    sessionStorage.clear();
  });

  it('sends a guest message and displays the answer and source', () => {
    const chat = fixture.componentInstance;
    chat.userMessage.set('What is your return policy?');
    chat.sendMessage();

    const request = http.expectOne({
      method: 'POST',
      url: 'http://localhost:8000/chat',
    });

    expect(request.request.body).toEqual({
      message: 'What is your return policy?',
      conversation_id: null,
      guest_session_id: guestSessionId,
    });

    request.flush({
      response: 'You can return items within 30 days.',
      sources: ['returns.md'],
      conversation_id: 42,
    });
    fixture.detectChanges();

    const widget: HTMLElement = fixture.nativeElement;
    expect(widget.textContent).toContain('You can return items within 30 days.');
    expect(widget.querySelector('.source-item')?.textContent).toContain('returns.md');
    expect(sessionStorage.getItem('conversation_id')).toBe('42');
  });

  it('shows a wait message when the backend returns 429', () => {
    const chat = fixture.componentInstance;
    chat.userMessage.set('What is your return policy?');
    chat.sendMessage();

    http.expectOne('http://localhost:8000/chat').flush(
      { detail: 'Too many requests' },
      { status: 429, statusText: 'Too Many Requests' },
    );
    fixture.detectChanges();

    const widget: HTMLElement = fixture.nativeElement;
    expect(widget.textContent).toContain('Too many messages. Please wait a minute');
    expect(chat.isLoading()).toBe(false);
  });
});