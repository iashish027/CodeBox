import { HttpClient, HttpErrorResponse, HttpHeaders, HttpParams } from '@angular/common/http';
import { Injectable, signal } from '@angular/core';
import {
  catchError,
  map,
  Observable,
  of,
  shareReplay,
  switchMap,
  tap,
  throwError,
  timeout
} from 'rxjs';

import { environment } from '../../../environments/environment';

export type HttpParamValue = string | number | boolean;
export type HttpParamsRecord = Record<
  string,
  HttpParamValue | readonly HttpParamValue[]
>;

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated';

export interface RequestOptions {
  headers?: HttpHeaders | Record<string, string | string[]>;
  params?: HttpParams | HttpParamsRecord;
  withCredentials?: boolean;
}

export interface AuthUser {
  id?: string | number;
  username?: string;
  email?: string;
  [key: string]: unknown;
}

export interface AuthResponse {
  user?: AuthUser;
  message?: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  readonly currentUser = signal<AuthUser | null>(null);
  readonly status = signal<AuthStatus>('loading');
  readonly initializationError = signal(false);

  private initialization$: Observable<void> | null = null;

  constructor(private readonly http: HttpClient) {}

  initialize(): Observable<void> {
    if (this.initialization$) return this.initialization$;

    this.status.set('loading');
    this.initializationError.set(false);
    this.initialization$ = this.http.get<AuthResponse>(`${environment.apiBaseUrl}/auth/me`).pipe(
      timeout({ first: 5000 }),
      tap(({ user }) => {
        if (!user) throw new Error('The current user response was empty.');
        this.setAuthenticated(user);
      }),
      map((): void => undefined),
      catchError((error: unknown) => {
        if (error instanceof HttpErrorResponse && error.status === 401) {
          this.setUnauthenticated();
        } else {
          // Keep the session unknown when the API is unavailable; don't show
          // logged-out controls or discard a session on a transient failure.
          this.initializationError.set(true);
          this.status.set('loading');
        }
        return of<void>(undefined);
      }),
      shareReplay({ bufferSize: 1, refCount: false })
    );

    return this.initialization$;
  }

  retryInitialization(): Observable<void> {
    this.initialization$ = null;
    return this.initialize();
  }

  setAuthenticated(user: AuthUser): void {
    this.currentUser.set(user);
    this.initializationError.set(false);
    this.status.set('authenticated');
  }

  setUnauthenticated(): void {
    this.currentUser.set(null);
    this.initializationError.set(false);
    this.status.set('unauthenticated');
  }

  signUp(
    body: { email: string; username: string; password: string },
    options: RequestOptions = {}
  ): Observable<AuthResponse> {
    return this.post<AuthResponse>(`${environment.apiBaseUrl}/auth/signup`, body, options).pipe(
      switchMap((response) => this.applyAuthResponse(response))
    );
  }

  signIn(
    body: { email?: string; username?: string; password: string },
    options: RequestOptions = {}
  ): Observable<AuthResponse> {
    return this.post<AuthResponse>(`${environment.apiBaseUrl}/auth/signin`, body, options).pipe(
      switchMap((response) => this.applyAuthResponse(response))
    );
  }

  refresh(options: RequestOptions = {}): Observable<AuthResponse> {
    return this.post<AuthResponse>(`${environment.apiBaseUrl}/auth/refresh`, {}, options).pipe(
      switchMap((response) => this.applyAuthResponse(response))
    );
  }

  private applyAuthResponse(response: AuthResponse): Observable<AuthResponse> {
    if (response.user) {
      this.setAuthenticated(response.user);
      return of(response);
    }

    return this.get<AuthResponse>(`${environment.apiBaseUrl}/auth/me`).pipe(
      tap(({ user }) => {
        if (!user) throw new Error('The current user response was empty.');
        this.setAuthenticated(user);
      }),
      map(({ user }) => ({ ...response, user }))
    );
  }

  logout(): Observable<void> {
    // Clear local auth state immediately, even if the server is unavailable.
    this.setUnauthenticated();
    return this.post<void>(`${environment.apiBaseUrl}/auth/logout`, {}, {}).pipe(
      timeout({ first: 5000 }),
      catchError((error: unknown) => throwError(() => error))
    );
  }

  get<T>(url: string, options: RequestOptions = {}): Observable<T> {
    return this.http.get<T>(url, options);
  }

  post<T, Body = unknown>(
    url: string,
    body: Body,
    options: RequestOptions = {}
  ): Observable<T> {
    return this.http.post<T>(url, body, options);
  }

  put<T, Body = unknown>(url: string, body: Body, options: RequestOptions = {}): Observable<T> {
    return this.http.put<T>(url, body, options);
  }

  patch<T, Body = unknown>(url: string, body: Body, options: RequestOptions = {}): Observable<T> {
    return this.http.patch<T>(url, body, options);
  }

  delete<T>(url: string, options: RequestOptions = {}): Observable<T> {
    return this.http.delete<T>(url, options);
  }

  verifyEmail(
    username: string,
    token: string,
    options: RequestOptions = {}
  ): Observable<Record<string, unknown>> {
    const params = new HttpParams().set('username', username).set('token', token);
    return this.get<Record<string, unknown>>(`${environment.apiBaseUrl}/auth/verify-email`, {
      ...options,
      params: options.params ?? params
    });
  }

  resendVerification(
    body: { email: string; username: string },
    options: RequestOptions = {}
  ): Observable<Record<string, unknown>> {
    return this.post<Record<string, unknown>>(
      `${environment.apiBaseUrl}/auth/resend-verification`,
      body,
      options
    );
  }
}
