import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';

import { App } from './app';
import { Chat } from './chat/chat';
import { API_BASE_URL } from './api-config';

describe('Storefront', () => {
  beforeEach(async () => {
    sessionStorage.clear();

    await TestBed.configureTestingModule({
      imports: [App],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: API_BASE_URL, useValue: 'http://localhost:8000' },
      ],
    }).compileComponents();
  });

  afterEach(() => {
    sessionStorage.clear();
  });

  it('renders the storefront title', () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    const page: HTMLElement = fixture.nativeElement;
    expect(page.querySelector('h1')?.textContent)
      .toContain('Smart tech. Simple shopping.');
  });

  it('clears the visible chat and session when the user clicks Logout', () => {
    sessionStorage.setItem('access_token', 'test-token');

    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    const chat: Chat = fixture.debugElement.query(By.directive(Chat)).componentInstance;
    chat.toggleChat();
    chat.messages.set([{ sender: 'bot', text: 'Private order details' }]);
    chat.conversationId.set(42);
    sessionStorage.setItem('conversation_id', '42');
    fixture.detectChanges();

    const page: HTMLElement = fixture.nativeElement;
    expect(page.textContent).toContain('Private order details');

    page.querySelector<HTMLButtonElement>('.auth-nav-button')!.click();
    fixture.detectChanges();

    expect(page.textContent).not.toContain('Private order details');
    expect(page.textContent).toContain('How can I help you today?');
    expect(chat.conversationId()).toBeNull();
    expect(sessionStorage.getItem('access_token')).toBeNull();
    expect(sessionStorage.getItem('conversation_id')).toBeNull();
  });
});