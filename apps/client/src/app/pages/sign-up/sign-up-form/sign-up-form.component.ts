import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/service/auth.service';

interface FormField {
  id: keyof SignUpFormData;
  label: string;
  type: string;
}

interface SignUpFormData {
  handle: string;
  email: string;
  password: string;
}

@Component({
    selector: 'app-sign-up-form',
    imports: [FormsModule],
    templateUrl: './sign-up-form.component.html',
    styleUrl: './sign-up-form.component.scss'
})
export class SignUpFormComponent {
  protected readonly isSubmitting = signal(false);
  protected readonly message = signal('');
  protected readonly errorMessage = signal('');

  constructor(private readonly authService: AuthService) {}

  protected readonly formFields: FormField[] = [
    { id: 'handle', label: 'Handle', type: 'text' },
    { id: 'email', label: 'Email', type: 'email' },
    { id: 'password', label: 'Password', type: 'password' }
  ];

  protected formData: SignUpFormData = {
    handle: '',
    email: '',
    password: ''
  };

  protected handleChange(fieldId: keyof SignUpFormData, event: Event): void {
    const input = event.target as HTMLInputElement;

    this.formData = {
      ...this.formData,
      [fieldId]: input.value
    };
  }

  protected handleSubmit(): void {
    if (this.isSubmitting()) return;

    this.isSubmitting.set(true);
    this.message.set('');
    this.errorMessage.set('');

    this.authService.signUp({
      email: this.formData.email,
      username: this.formData.handle,
      password: this.formData.password
    }).pipe(finalize(() => this.isSubmitting.set(false))).subscribe({
      next: () => {
        this.message.set('Account created. Check your email to verify it.');
        this.formData = { handle: '', email: '', password: '' };
      },
      error: (error: { error?: { message?: string; detail?: string } }) => {
        this.errorMessage.set(error.error?.message ?? error.error?.detail ?? 'Signup failed. Please try again.');
      }
    });
  }
}
