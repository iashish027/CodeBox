import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { distinctUntilChanged, map, switchMap, tap } from 'rxjs';

import { Problem, ProblemService } from '../../core/service/problem.service';

@Component({
  selector: 'app-problem-detail',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './problem-detail.component.html',
  styleUrl: './problem-detail.component.scss'
})
export class ProblemDetailComponent implements OnInit {
  protected readonly problem = signal<Problem | null>(null);
  protected readonly loading = signal(true);
  protected readonly errorMessage = signal('');
  private readonly destroyRef = inject(DestroyRef);

  constructor(
    private readonly route: ActivatedRoute,
    private readonly problemService: ProblemService
  ) {}

  ngOnInit(): void {
    this.route.paramMap.pipe(
      map((params) => params.get('slug') ?? ''),
      distinctUntilChanged(),
      tap(() => {
        this.loading.set(true);
        this.errorMessage.set('');
        this.problem.set(null);
      }),
      switchMap((slug) => this.problemService.get(slug)),
      takeUntilDestroyed(this.destroyRef)
    ).subscribe({
      next: (problem) => {
        this.problem.set(problem);
        this.loading.set(false);
      },
      error: (error: unknown) => {
        this.loading.set(false);
        this.errorMessage.set(this.readError(error));
      }
    });
  }

  protected get examples(): { input: string; output: string }[] {
    const problem = this.problem();
    if (!problem) return [];
    if (problem.examples.length > 0) return problem.examples;
    if (problem.sampleInput || problem.sampleOutput) {
      return [{ input: problem.sampleInput ?? '', output: problem.sampleOutput ?? '' }];
    }
    return [];
  }

  protected difficultyLabel(difficulty: string): string {
    return difficulty.charAt(0) + difficulty.slice(1).toLowerCase();
  }

  private readError(error: unknown): string {
    if (error instanceof HttpErrorResponse && error.status === 404) {
      return 'This problem could not be found. It may have been removed or its link may be incorrect.';
    }
    if (error instanceof HttpErrorResponse && error.status === 0) {
      return 'Could not reach the problem service. Check that the API is running and try again.';
    }
    if (error instanceof HttpErrorResponse && error.status === 401) {
      return 'Your session has expired. Sign in again to view this problem.';
    }
    return 'This problem could not be loaded. Please try again from the problem set.';
  }
}
