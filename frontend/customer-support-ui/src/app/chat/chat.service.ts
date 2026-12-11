import { Injectable, inject } from '@angular/core';
import { Message } from './message';
import { HttpClient } from '@angular/common/http';
import { Observable, map } from 'rxjs';
import { AuthService } from '../auth/auth.service';
import { API_BASE_URL } from '../api-config';

interface ChatResponse {
  response: string;
  sources: string[];
  conversation_id: number | null;
}

export interface ChatResult {
  message: Message,
  conversationId: number | null;
}

@Injectable({
  providedIn: 'root'
})
export class ChatService {

  private readonly apiBaseUrl = inject(API_BASE_URL);
  private apiUrl = `${this.apiBaseUrl}/chat`;

  constructor(
    private http: HttpClient,
    private authService: AuthService
  ) {}

  sendMessage(
    userMessage: string,
    conversationId: number | null,
    guestSessionId: string | null
  ): Observable<ChatResult> {

    return this.http
      .post<ChatResponse>(
        this.apiUrl,
      {
        message: userMessage,
        conversation_id: conversationId,
        guest_session_id: guestSessionId
      }
    )
    .pipe(
      map(response => ({
        message: {
          sender: 'bot' as const,
          text: response.response,
          sources: response.sources
        },
        conversationId: response.conversation_id
      }))
    );
  }

  getConversationMessages(
    conversationId: number
  ): Observable<Message[]> {

    return this.http.get<Message[]>(
      `${this.apiBaseUrl}/conversations/${conversationId}/messages`
    );
  }
}