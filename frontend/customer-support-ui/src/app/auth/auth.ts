import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-auth',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './auth.html',
  styleUrl: './auth.css'
})
export class AuthComponent {
  email = signal('');
  password = signal('');
  isRegisterMode = signal(false);
  errorMessage = signal('');

  constructor(private authService: AuthService) {}

  submit(): void {
    this.errorMessage.set('');

    const email = this.email().trim();
    const password = this.password();

    const request$ = this.isRegisterMode()
      ? this.authService.register(email, password)
      : this.authService.login(email, password);

    request$.subscribe({
      next: () => {
        this.errorMessage.set('');
        this.email.set('');
        this.password.set('');
      },

      error: error => {
        this.errorMessage.set(
          error.error?.detail ?? 'Authentication failed.'
        );
      }
    });
  }

  toggleMode(): void {
    this.isRegisterMode.update(value => !value);
    this.errorMessage.set('');
  }
}