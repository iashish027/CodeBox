import { CanActivateFn, Router } from '@angular/router';
import { inject } from '@angular/core';
import { map } from 'rxjs';

import { AuthService } from './auth.service';

export const authenticatedGuard: CanActivateFn = (_route, state) => {
  const authService = inject(AuthService);
  const router = inject(Router);

  return authService.initialize().pipe(
    map(() => {
      const status = authService.status();

      if (status === 'authenticated') return true;
      if (status === 'unauthenticated') {
        return router.createUrlTree(['/login'], { queryParams: { returnUrl: state.url } });
      }

      // Authentication could not be checked because the API was unavailable.
      return false;
    })
  );
};

export const guestGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  const router = inject(Router);

  return authService.initialize().pipe(
    map(() => {
      const status = authService.status();

      if (status === 'authenticated') return router.createUrlTree(['/']);
      return status === 'unauthenticated';
    })
  );
};
