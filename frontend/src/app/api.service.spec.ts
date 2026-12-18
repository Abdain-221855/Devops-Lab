import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ApiService } from './api.service';

describe('ApiService', () => {
  let service: ApiService;
  let http: HttpTestingController;

  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('stores the token after login and sends it on authenticated calls', () => {
    service.login('a@example.com', 'password1').subscribe();
    http.expectOne('/api/auth/login').flush({ token: 'abc', expires_in: 10, user: { id: 1, name: 'A', email: 'a@example.com' } });
    expect(service.isAuthenticated).toBeTrue();

    service.submissions().subscribe();
    const req = http.expectOne('/api/submissions');
    expect(req.request.headers.get('Authorization')).toBe('Bearer abc');
    req.flush({ items: [] });
  });

  it('requests catalog pages with pagination params', () => {
    service.catalog(2, 5).subscribe();
    const req = http.expectOne((r) => r.url === '/api/catalog');
    expect(req.request.params.get('page')).toBe('2');
    expect(req.request.params.get('per_page')).toBe('5');
    req.flush({ page: 2, per_page: 5, total: 60, items: [] });
  });

  it('clears the session on logout', () => {
    service.login('a@example.com', 'password1').subscribe();
    http.expectOne('/api/auth/login').flush({ token: 'abc', expires_in: 10, user: { id: 1, name: 'A', email: 'a@example.com' } });
    service.logout();
    http.expectOne('/api/auth/logout').flush({});
    expect(service.isAuthenticated).toBeFalse();
  });
});
