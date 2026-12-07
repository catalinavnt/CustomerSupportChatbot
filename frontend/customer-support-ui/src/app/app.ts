import { Component, OnInit, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Chat } from './chat/chat';
import { AuthComponent } from './auth/auth';
import { AuthService } from './auth/auth.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, Chat, AuthComponent],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements OnInit {
  protected readonly title = signal('customer-support-ui');

  constructor(public authService: AuthService) {}

  ngOnInit() {
    window.history.scrollRestoration = 'manual';
    window.scrollTo(0, 0);
  }

  logout(): void {
    this.authService.logout();
  }
}
