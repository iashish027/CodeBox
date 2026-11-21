import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';

import { AuthService } from './auth.service';

/** Adds the current access token and allows the browser to send auth cookies. */
export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const authService = inject(AuthService);
  const accessToken = authService.getAccessToken();

  let headers = request.headers;
  if (accessToken && !headers.has('Authorization')) {
    headers = headers.set('Authorization', `Bearer ${accessToken}`);
  }

  return next(request.clone({
    headers,
    withCredentials: true
  }));
};
