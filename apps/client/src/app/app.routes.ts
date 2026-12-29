import { Routes } from '@angular/router';

import { EmptyPageComponent } from './pages/empty-page.component';
import { SignInComponent } from './pages/sign-in/sign-in.component';
import { SignUpComponent } from './pages/sign-up/sign-up.component';
import { ProblemListComponent } from './pages/problems/problem-list.component';
import { ProblemDetailComponent } from './pages/problems/problem-detail.component';
import { authenticatedGuard, guestGuard } from './core/service/auth.guards';

export const routes: Routes = [
  { path: '', component: EmptyPageComponent, pathMatch: 'full' },
  { path: 'login', component: SignInComponent, canActivate: [guestGuard] },
  { path: 'problems', component: ProblemListComponent, canActivate: [authenticatedGuard] },
  { path: 'problems/:slug', component: ProblemDetailComponent, canActivate: [authenticatedGuard] },
  { path: 'contest', component: EmptyPageComponent, canActivate: [authenticatedGuard] },
  { path: 'signup', component: SignUpComponent, canActivate: [guestGuard] }
];
