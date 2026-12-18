import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

export const API_BASE = '/api';

export interface AuthUser {
  id: number;
  name: string;
  email: string;
}

export interface LoginResponse {
  token: string;
  expires_in: number;
  user: AuthUser;
}

export interface CatalogItem {
  id: number;
  class: string;
  type_of_travel: string;
  actual_label: string;
  features?: Record<string, string | number>;
}

export interface CatalogPage {
  page: number;
  per_page: number;
  total: number;
  items: CatalogItem[];
}

export interface PredictionResult {
  prediction: string;
  probability_satisfied: number;
  explanation?: { feature: string; contribution: number }[];
}

export interface SubmissionRow {
  id: number;
  catalog_id: number | null;
  prediction: string;
  probability: number;
  created_at: string;
}

/** Thin client for the PHP REST API (auth, catalog, research-model submissions). */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private token: string | null = sessionStorage.getItem('airline_token');

  get isAuthenticated(): boolean {
    return this.token !== null;
  }

  register(name: string, email: string, password: string): Observable<{ user: AuthUser }> {
    return this.http.post<{ user: AuthUser }>(`${API_BASE}/auth/register`, { name, email, password });
  }

  login(email: string, password: string): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${API_BASE}/auth/login`, { email, password }).pipe(
      tap((response) => {
        this.token = response.token;
        sessionStorage.setItem('airline_token', response.token);
      }),
    );
  }

  logout(): void {
    if (this.token !== null) {
      this.http.post(`${API_BASE}/auth/logout`, {}, { headers: this.authHeaders() }).subscribe({ error: () => undefined });
    }
    this.token = null;
    sessionStorage.removeItem('airline_token');
  }

  catalog(page: number, perPage = 8): Observable<CatalogPage> {
    return this.http.get<CatalogPage>(`${API_BASE}/catalog`, { params: { page, per_page: perPage } });
  }

  catalogItem(id: number): Observable<CatalogItem> {
    return this.http.get<CatalogItem>(`${API_BASE}/catalog/${id}`);
  }

  submitCatalogRecord(catalogId: number): Observable<PredictionResult & { id: number }> {
    return this.http.post<PredictionResult & { id: number }>(
      `${API_BASE}/submissions`,
      { catalog_id: catalogId },
      { headers: this.authHeaders() },
    );
  }

  submissions(): Observable<{ items: SubmissionRow[] }> {
    return this.http.get<{ items: SubmissionRow[] }>(`${API_BASE}/submissions`, { headers: this.authHeaders() });
  }

  private authHeaders(): HttpHeaders {
    return new HttpHeaders(this.token ? { Authorization: `Bearer ${this.token}` } : {});
  }
}
