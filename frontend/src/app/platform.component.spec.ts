import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { PlatformComponent } from './platform.component';

describe('PlatformComponent', () => {
  it('loads the catalog from the PHP API on init and computes page count', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(PlatformComponent);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.expectOne((r) => r.url === '/api/catalog').flush({
      page: 1,
      per_page: 8,
      total: 60,
      items: [{ id: 1, class: 'Eco', type_of_travel: 'Personal Travel', actual_label: 'satisfied' }],
    });
    fixture.detectChanges();
    expect(fixture.componentInstance.totalPages).toBe(8);
    expect(fixture.nativeElement.querySelector('#catalog-table tbody tr')).not.toBeNull();
    expect(fixture.componentInstance.loggedIn).toBeFalse();
  });
});
