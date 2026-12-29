import { Component, computed } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/service/auth.service';
import { LogoComponent } from '../logo/logo.component';

@Component({
    selector: 'app-header',
    imports: [LogoComponent, RouterLink],
    templateUrl: './header.component.html',
    styleUrl: './header.component.scss'
})
export class HeaderComponent {
  readonly authStatus = this.authService.status;
  readonly initializationError = this.authService.initializationError;
  readonly currentUser = this.authService.currentUser;
  readonly avatarInitial = computed(() => {
    const user = this.currentUser();
    const label = user?.username || user?.email || 'User';
    return label.trim().charAt(0).toUpperCase() || 'U';
  });

  constructor(
    private readonly authService: AuthService,
    private readonly router: Router
  ) {}

  logout(): void {
    this.authService.logout().subscribe({ error: () => undefined });
    void this.router.navigateByUrl('/');
  }

  retryAuthenticationCheck(): void {
    this.authService.retryInitialization().subscribe();
  }
}
