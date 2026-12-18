import { DecimalPipe, KeyValuePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject } from '@angular/core';
import { AnalysisPayload } from './analysis-data.model';
import { API_BASE } from './api.service';
import { PlatformComponent } from './platform.component';

@Component({
  selector: 'airline-root',
  standalone: true,
  imports: [DecimalPipe, KeyValuePipe, FormsModule, PlatformComponent],
  templateUrl: './app.component.html',
})
export class AppComponent implements OnInit {
  private readonly http = inject(HttpClient);

  data: AnalysisPayload | null = null;
  loading = true;
  errorMessage: string | null = null;

  passengerForm: Record<string, string | number> = {
    Gender: 'Female',
    'Customer Type': 'Loyal Customer',
    'Type of Travel': 'Business travel',
    Class: 'Business',
    Age: 35,
    'Flight Distance': 1200,
    'Departure Delay in Minutes': 0,
    'Arrival Delay in Minutes': 0,
    'Inflight wifi service': 4,
    'Departure/Arrival time convenient': 4,
    'Ease of Online booking': 4,
    'Gate location': 4,
    'Food and drink': 4,
    'Online boarding': 4,
    'Seat comfort': 4,
    'Inflight entertainment': 4,
    'On-board service': 4,
    'Leg room service': 4,
    'Baggage handling': 4,
    'Checkin service': 4,
    'Inflight service': 4,
    Cleanliness: 4,
  };

  genderOptions = ['Female', 'Male'];
  customerOptions = ['Loyal Customer', 'disloyal Customer'];
  travelOptions = ['Business travel', 'Personal Travel'];
  classOptions = ['Eco', 'Eco Plus', 'Business'];
  ratingFields = [
    'Inflight wifi service',
    'Departure/Arrival time convenient',
    'Ease of Online booking',
    'Gate location',
    'Food and drink',
    'Online boarding',
    'Seat comfort',
    'Inflight entertainment',
    'On-board service',
    'Leg room service',
    'Baggage handling',
    'Checkin service',
    'Inflight service',
    'Cleanliness',
  ];

  predictionResult: any = null;
  predictionError: string | null = null;
  uploadResult: any = null;
  uploadError: string | null = null;
  selectedCsvName: string | null = null;

  ngOnInit(): void {
    this.http.get<AnalysisPayload>('assets/data/analysis.json').subscribe({
      next: (data) => {
        this.data = data;
        this.loading = false;
      },
      error: () => {
        this.errorMessage =
          'Analysis results are not available yet. Run the Python workflow from the repository root, then rebuild the showcase.';
        this.loading = false;
      },
    });
  }

  formatPercent(value: number): string {
    return `${(value * 100).toFixed(1)}%`;
  }

  formatPValue(value: number): string {
    return value < 0.001 ? '<0.001' : value.toFixed(3);
  }

  modelTitle(name: string): string {
    if (name === 'pca_10_logistic_regression') {
      return '10-component PCA + logistic regression';
    }
    if (name === 'paper_table_feature_sensitivity_with_TOTAL') {
      return 'Paper-table covariates + TOTAL (sensitivity)';
    }
    return 'Original-feature logistic regression';
  }

  runPrediction(): void {
    this.predictionResult = null;
    this.predictionError = null;
    const payload: unknown = { ...this.passengerForm };
    this.http.post<any>(`${API_BASE}/predict`, payload).subscribe({
      next: (result) => (this.predictionResult = result),
      error: (error) =>
        (this.predictionError = error.error?.error ?? 'Could not reach the prediction API.'),
    });
  }

  uploadCsv(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    this.selectedCsvName = file.name;
    this.uploadResult = null;
    this.uploadError = null;
    const form = new FormData();
    form.append('file', file);
    this.http.post<any>(`${API_BASE}/predict-upload`, form).subscribe({
      next: (result) => (this.uploadResult = result),
      error: (error) => this.uploadError = error.error?.error ?? 'Could not upload the CSV.',
    });
  }

  officialTestAccuracy(name: string): number | null {
    const result = this.data?.modeling.official_test?.models?.find((model: any) => model.name === name);
    return result?.accuracy ?? null;
  }
}
