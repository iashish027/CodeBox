import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';

function isApiRequest(requestUrl: URL): boolean {
  const apiUrl = new URL(environment.apiBaseUrl || '/', window.location.origin);
  const apiPath = apiUrl.pathname.replace(/\/+$/, '') || '/';
  const pathMatches = apiPath === '/' || requestUrl.pathname.startsWith(`${apiPath}/`) || requestUrl.pathname === apiPath;
  return requestUrl.origin === apiUrl.origin && pathMatches;
}

function isAuthenticationEndpoint(pathname: string): boolean {
  return /\/auth\/(signup|signin|refresh|me|logout|verify-email|resend-verification)(?:\/|$)/.test(pathname);
}

/** Sends cookies only to this app's API and clears stale UI state on API 401s. */
export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const authService = inject(AuthService);
  const router = inject(Router);
  const requestUrl = new URL(request.url, window.location.origin);
  const apiRequest = isApiRequest(requestUrl);
  const authEndpoint = isAuthenticationEndpoint(requestUrl.pathname);

  return next(request.clone({ withCredentials: apiRequest })).pipe(
    catchError((error: unknown) => {
      if (
        apiRequest &&
        !authEndpoint &&
        error instanceof HttpErrorResponse &&
        error.status === 401 &&
        authService.status() !== 'unauthenticated'
      ) {
        authService.setUnauthenticated();
        const returnUrl = router.url;
        void router.navigate(['/login'], { queryParams: { returnUrl } });
      }
      return throwError(() => error);
    })
  );
};
