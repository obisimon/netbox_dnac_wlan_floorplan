import { HttpClient, HttpResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { AppConfig, Credentials, GenerateRequest, PrintReport, SiteTreeResponse } from './models';

@Injectable({ providedIn: 'root' })
export class FloorplanApiService {
  private readonly http = inject(HttpClient);

  getConfig(): Observable<AppConfig> {
    return this.http.get<AppConfig>('/api/config');
  }

  loadFloors(credentials: Credentials): Observable<SiteTreeResponse> {
    return this.http.post<SiteTreeResponse>('/api/floors', credentials);
  }

  generate(request: GenerateRequest): Observable<HttpResponse<Blob>> {
    return this.http.post('/api/generate', request, {
      observe: 'response',
      responseType: 'blob',
    });
  }

  getReport(token: string): Observable<PrintReport> {
    return this.http.get<PrintReport>(`/api/report/${encodeURIComponent(token)}`);
  }
}
