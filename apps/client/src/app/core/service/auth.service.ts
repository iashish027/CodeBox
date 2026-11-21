import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';

export type HttpParamValue = string | number | boolean;
export type HttpParamsRecord = Record<
  string,
  HttpParamValue | readonly HttpParamValue[]
>;

export interface RequestOptions {
  headers?: HttpHeaders | Record<string, string | string[]>;
  params?: HttpParams | HttpParamsRecord;
  withCredentials?: boolean;
}

export interface AuthUser {
  id?: string;
  username?: string;
  email?: string;
  [key: string]: unknown;
}

export interface AuthResponse {
  token: string;
  user: AuthUser;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private accessToken: string | null = null;

  constructor(private readonly http: HttpClient) {}

  getAccessToken(): string | null {
    return this.accessToken;
  }

  setAccessToken(token: string | null): void {
    this.accessToken = token;
  }

  clearSession(): void {
    this.accessToken = null;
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

  put<T, Body = unknown>(
    url: string,
    body: Body,
    options: RequestOptions = {}
  ): Observable<T> {
    return this.http.put<T>(url, body, options);
  }

  patch<T, Body = unknown>(
    url: string,
    body: Body,
    options: RequestOptions = {}
  ): Observable<T> {
    return this.http.patch<T>(url, body, options);
  }

  delete<T>(url: string, options: RequestOptions = {}): Observable<T> {
    return this.http.delete<T>(url, options);
  }

  signUp(
    body: { email: string; username: string; password: string },
    options: RequestOptions = {}
  ): Observable<Record<string, unknown>> {
    return this.post<Record<string, unknown>>(
      `${environment.apiBaseUrl}/auth/signup`,
      body,
      options
    );
  }

  signIn(
    body: { email?: string; username?: string; password: string },
    options: RequestOptions = {}
  ): Observable<AuthResponse> {
    return this.post<AuthResponse>(`${environment.apiBaseUrl}/auth/signin`, body, options).pipe(
      tap(({ token }) => this.setAccessToken(token))
    );
  }

  refresh(options: RequestOptions = {}): Observable<AuthResponse> {
    return this.post<AuthResponse>(`${environment.apiBaseUrl}/auth/refresh`, {}, options).pipe(
      tap(({ token }) => this.setAccessToken(token))
    );
  }

  verifyEmail(
    username: string,
    token: string,
    options: RequestOptions = {}
  ): Observable<Record<string, unknown>> {
    const params = new HttpParams().set('username', username).set('token', token);
    return this.get<Record<string, unknown>>(
      `${environment.apiBaseUrl}/auth/verify-email`,
      {
        ...options,
        params: options.params ?? params
      }
    );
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
