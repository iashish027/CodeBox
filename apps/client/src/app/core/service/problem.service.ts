import { Injectable } from '@angular/core';

import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';

export interface ProblemExample {
  input: string;
  output: string;
}

export interface Problem {
  id: number;
  title: string;
  slug: string;
  description: string;
  sampleInput: string | null;
  sampleOutput: string | null;
  examples: ProblemExample[];
  inputFormat: string | null;
  outputFormat: string | null;
  constraints: string[];
  difficulty: 'EASY' | 'MEDIUM' | 'HARD' | string;
  timeLimit: number;
  memoryLimit: number;
  createdAt: string | null;
}

@Injectable({ providedIn: 'root' })
export class ProblemService {
  private readonly endpoint = '/problems';

  constructor(private readonly auth: AuthService) {}

  list() {
    return this.auth.get<Problem[]>(`${environment.apiBaseUrl}${this.endpoint}`);
  }

  get(slug: string) {
    return this.auth.get<Problem>(`${environment.apiBaseUrl}${this.endpoint}/${encodeURIComponent(slug)}`);
  }
}
