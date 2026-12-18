import { DecimalPipe } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  ApiService,
  AuthUser,
  CatalogItem,
  CatalogPage,
  PredictionResult,
  SubmissionRow,
} from './api.service';

@Component({
  selector: 'airline-platform',
  standalone: true,
  imports: [FormsModule, DecimalPipe],
  templateUrl: './platform.component.html',
})
export class PlatformComponent implements OnInit {
  private readonly api = inject(ApiService);

  mode: 'login' | 'register' = 'register';
  name = '';
  email = '';
  password = '';
  user: AuthUser | null = null;
  authMessage: string | null = null;
  authError: string | null = null;

  catalog: CatalogPage | null = null;
  catalogPage = 1;
  catalogError: string | null = null;
  selected: CatalogItem | null = null;
  featureEntries: { name: string; value: string | number }[] = [];

  result: (PredictionResult & { id: number }) | null = null;
  submitError: string | null = null;
  history: SubmissionRow[] = [];

  ngOnInit(): void {
    this.loadCatalog(1);
  }

  get loggedIn(): boolean {
    return this.user !== null;
  }

  get totalPages(): number {
    return this.catalog ? Math.max(1, Math.ceil(this.catalog.total / this.catalog.per_page)) : 1;
  }

  submitAuth(): void {
    this.authError = null;
    this.authMessage = null;
    if (this.mode === 'register') {
      this.api.register(this.name, this.email, this.password).subscribe({
        next: () => {
          this.mode = 'login';
          this.authMessage = 'Account created. Sign in to continue.';
        },
        error: (error) => (this.authError = error.error?.error ?? 'Registration failed.'),
      });
      return;
    }
    this.api.login(this.email, this.password).subscribe({
      next: (response) => {
        this.user = response.user;
        this.password = '';
        this.loadHistory();
      },
      error: (error) => (this.authError = error.error?.error ?? 'Sign in failed.'),
    });
  }

  logout(): void {
    this.api.logout();
    this.user = null;
    this.history = [];
    this.result = null;
  }

  loadCatalog(page: number): void {
    this.catalogError = null;
    this.api.catalog(page).subscribe({
      next: (data) => {
        this.catalog = data;
        this.catalogPage = data.page;
      },
      error: () => (this.catalogError = 'The PHP API is not reachable from this page.'),
    });
  }

  openRecord(item: CatalogItem): void {
    this.result = null;
    this.submitError = null;
    this.api.catalogItem(item.id).subscribe({
      next: (detail) => {
        this.selected = detail;
        this.featureEntries = Object.entries(detail.features ?? {}).map(([name, value]) => ({ name, value }));
      },
      error: () => (this.catalogError = 'Could not load that record.'),
    });
  }

  runModel(): void {
    if (!this.selected) return;
    this.submitError = null;
    this.api.submitCatalogRecord(this.selected.id).subscribe({
      next: (result) => {
        this.result = result;
        this.loadHistory();
      },
      error: (error) => (this.submitError = error.error?.error ?? 'Submission failed.'),
    });
  }

  loadHistory(): void {
    this.api.submissions().subscribe({
      next: (data) => (this.history = data.items),
      error: () => (this.history = []),
    });
  }
}
