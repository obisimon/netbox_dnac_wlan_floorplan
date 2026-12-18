import {
  ChangeDetectionStrategy,
  Component,
  Injector,
  afterNextRender,
  inject,
  signal,
} from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { FloorplanApiService } from '../api/floorplan-api.service';
import { PrintReport } from '../api/models';

@Component({
  selector: 'app-print-report',
  templateUrl: './print-report.html',
  styleUrl: './print-report.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PrintReportComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(FloorplanApiService);
  private readonly injector = inject(Injector);

  protected readonly report = signal<PrintReport | null>(null);
  protected readonly error = signal('');

  constructor() {
    document.body.classList.add('print-report');
    void this.load();
  }

  protected coord(value: number | null): string {
    return value === null || value === undefined ? '' : String(value);
  }

  private async load(): Promise<void> {
    const token = this.route.snapshot.paramMap.get('token') ?? '';
    try {
      const report = await firstValueFrom(this.api.getReport(token));
      this.report.set(report);
      document.title = report.title;
      await this.nextRender();
      await this.imagesReady();
      await document.fonts.ready;
      document.body.dataset['printReady'] = 'true';
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to load report';
      this.error.set(message);
      document.body.dataset['printError'] = message;
      document.body.dataset['printReady'] = 'true';
    }
  }

  private nextRender(): Promise<void> {
    return new Promise<void>((resolve) => {
      afterNextRender(() => resolve(), { injector: this.injector });
    });
  }

  private async imagesReady(): Promise<void> {
    for (let attempt = 0; attempt < 100; attempt++) {
      const images = Array.from(document.images);
      if (images.length > 0 && images.every((image) => image.complete)) {
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
  }
}
