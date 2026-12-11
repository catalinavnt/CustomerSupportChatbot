import { Injectable, signal, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { API_BASE_URL } from '../api-config';

interface AuthResponse {
  access_token: string;
  token_type: string;
  conversation_id: number | null;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private readonly apiUrl = `${inject(API_BASE_URL)}/auth`;
  private readonly TOKEN_KEY = 'access_token';
  private readonly GUEST_SESSION_KEY = 'guest_session_id';
  private readonly CONVERSATION_KEY = 'conversation_id';

  isAuthenticated = signal(
    sessionStorage.getItem(this.TOKEN_KEY) !== null
  );

  constructor(private http: HttpClient) {}

  login(email: string, password: string): Observable<AuthResponse> {
    const guestSessionId = sessionStorage.getItem(
      this.GUEST_SESSION_KEY
    );

    return this.http
      .post<AuthResponse>(`${this.apiUrl}/login`, {
        email,
        password,
        guest_session_id: guestSessionId
      })
      .pipe(
        tap(response => {
          sessionStorage.setItem(
            this.TOKEN_KEY,
            response.access_token
          );

          if (response.conversation_id !== null) {
            sessionStorage.setItem(
              this.CONVERSATION_KEY,
              response.conversation_id.toString()
            );
          }

          sessionStorage.removeItem(
            this.GUEST_SESSION_KEY
          );

          this.isAuthenticated.set(true);
        })
      );
  }

  register(email: string, password: string): Observable<AuthResponse> {
    const guestSessionId = sessionStorage.getItem(
      this.GUEST_SESSION_KEY
    );

    return this.http
      .post<AuthResponse>(`${this.apiUrl}/register`, {
        email,
        password,
        guest_session_id: guestSessionId
      })
      .pipe(
        tap(response => {
          sessionStorage.setItem(
            this.TOKEN_KEY,
            response.access_token
          );

          if (response.conversation_id !== null) {
            sessionStorage.setItem(
              this.CONVERSATION_KEY,
              response.conversation_id.toString()
            );
          }

          sessionStorage.removeItem(
            this.GUEST_SESSION_KEY
          );

          this.isAuthenticated.set(true);
        })
      );
  }

  getToken(): string | null {
    return sessionStorage.getItem(this.TOKEN_KEY);
  }

  logout(): void {
    sessionStorage.removeItem(this.TOKEN_KEY);
    sessionStorage.removeItem('conversation_id');

    this.isAuthenticated.set(false);
  }
}