import { Component, signal, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ChatService } from './chat.service';
import { Message } from './message';
import { AuthService } from '../auth/auth.service';

@Component({
  selector: 'app-chat',
  imports: [FormsModule],
  templateUrl: './chat.html',
  styleUrl: './chat.css'
})
export class Chat implements OnInit {

  isChatOpen = signal(false);
  userMessage = signal('');
  isLoading = signal(false);
  conversationId = signal<number | null>(null);

  messages = signal<Message[]>([
    {
      sender: 'bot',
      text: 'Hi! 👋 How can I help you today?'
    }
  ]);

  private readonly CONVERSATION_KEY = 'conversation_id';
  private readonly GUEST_SESSION_KEY = 'guest_session_id';

  constructor(
    private chatService: ChatService,
    private authService:AuthService
  ) {}

  private getGuestSessionId(): string {
    let guestSessionId = sessionStorage.getItem(
      this.GUEST_SESSION_KEY
    );

    if (!guestSessionId) {
      guestSessionId = crypto.randomUUID();

      sessionStorage.setItem(
        this.GUEST_SESSION_KEY,
        guestSessionId
      );
    }

    return guestSessionId;
  }

  ngOnInit() {
    const savedConversationId =
      sessionStorage.getItem(this.CONVERSATION_KEY);

    if (!savedConversationId) {
      return;
    }

    const conversationId = Number(savedConversationId);

    this.conversationId.set(conversationId);

    this.chatService
      .getConversationMessages(conversationId)
      .subscribe({
        next: messages => {
          this.messages.set(messages);
        },

      error: error => {
        console.error(
          'Failed to load conversation:',
          error
        );

        sessionStorage.removeItem(
          this.CONVERSATION_KEY
        );

        this.conversationId.set(null);
      }
    });
  }

  toggleChat() {
    this.isChatOpen.update(value => !value);
  }

  sendMessage() {
    const text = this.userMessage().trim();

    if (!text || this.isLoading()) {
      return;
    }

    const guestSessionId = this.authService.isAuthenticated()
      ? null
      : this.getGuestSessionId();

    const history = this.messages();

    const newUserMessage: Message = {
      sender: 'user',
      text: text
    };

    this.messages.update(messages => [
      ...messages,
      newUserMessage
    ]);

    this.userMessage.set('');
    this.isLoading.set(true);

    this.chatService
      .sendMessage(text, this.conversationId(), guestSessionId)
      .subscribe({
        next: result => {
          this.conversationId.set(result.conversationId);

          if (result.conversationId !== null) {
            sessionStorage.setItem(
              this.CONVERSATION_KEY,
              result.conversationId.toString()
            );
          }

          this.messages.update(messages => [
            ...messages,
            result.message
          ]);

          this.isLoading.set(false);
        },

      error: error => {
        console.error('Chat request failed:', error);

          this.messages.update(messages => [
            ...messages,
            {
              sender: 'bot',
              text: error.status === 429
                ? 'Too many messages. Please wait a minute before trying again.'
                : 'Sorry, something went wrong.'
            }
          ]);

          this.isLoading.set(false);
      }
    });
  }

  clearConversation() {
    this.messages.set([
      {
        sender: 'bot',
        text: 'Hi! 👋 How can I help you today?'
      }
    ]);

    this.conversationId.set(null);

    sessionStorage.removeItem(
      this.CONVERSATION_KEY
    );
    sessionStorage.removeItem(
      this.GUEST_SESSION_KEY
    );
  }
}