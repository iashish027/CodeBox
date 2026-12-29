import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../../core/service/auth.service';

@Component({
  selector: 'app-sign-in',
  imports: [FormsModule],
  templateUrl: './sign-in.component.html',
  styleUrl: './sign-in.component.scss'
})
export class SignInComponent {
  protected readonly isSubmitting = signal(false);
  protected readonly errorMessage = signal('');
  protected identifier = '';
  protected password = '';

  constructor(
    private readonly authService: AuthService,
    private readonly router: Router,
    private readonly route: ActivatedRoute
  ) {}

  protected handleSubmit(): void {
    if (this.isSubmitting()) return;

    this.isSubmitting.set(true);
    this.errorMessage.set('');

    const identifier = this.identifier.trim();
    const credentials = identifier.includes('@')
      ? { email: identifier, password: this.password }
      : { username: identifier, password: this.password };

    this.authService.signIn(credentials)
      .pipe(finalize(() => this.isSubmitting.set(false)))
      .subscribe({
        next: () => {
          const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');
          const destination = returnUrl?.startsWith('/') && !returnUrl.startsWith('//')
            ? returnUrl
            : '/';
          void this.router.navigateByUrl(destination);
        },
        error: (error: { error?: { message?: string; detail?: string } }) => {
          this.errorMessage.set(
            error.error?.message ?? error.error?.detail ?? 'Sign in failed. Please try again.'
          );
        }
      });
  }
}
