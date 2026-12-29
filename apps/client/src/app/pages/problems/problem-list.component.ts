import { Component, OnInit, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { Problem, ProblemService } from '../../core/service/problem.service';

@Component({
  selector: 'app-problem-list',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './problem-list.component.html',
  styleUrl: './problem-list.component.scss'
})
export class ProblemListComponent implements OnInit {
  protected readonly problems = signal<Problem[]>([]);
  protected readonly loading = signal(true);
  protected readonly errorMessage = signal('');

  constructor(private readonly problemService: ProblemService) {}

  ngOnInit(): void {
    this.loadProblems();
  }

  protected loadProblems(): void {
    this.loading.set(true);
    this.errorMessage.set('');

    this.problemService.list().pipe(finalize(() => this.loading.set(false))).subscribe({
      next: (problems) => this.problems.set(problems),
      error: (error: unknown) => {
        this.errorMessage.set(this.readError(error));
        this.problems.set([]);
      }
    });
  }

  protected difficultyLabel(difficulty: string): string {
    return difficulty.charAt(0) + difficulty.slice(1).toLowerCase();
  }

  private readError(error: unknown): string {
    if (error instanceof HttpErrorResponse && error.status === 0) {
      return 'Could not reach the problem service. Check that the API is running and try again.';
    }

    if (error instanceof HttpErrorResponse && error.status === 401) {
      return 'Your session has expired. Sign in again to view problems.';
    }

    return 'Problems could not be loaded. Please try again.';
  }
}
