import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  Signal as AngularSignal,
  computed,
  inject,
  signal,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import {
  NonNullableFormBuilder,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { ObAlertModule } from '@oblique/oblique';
import { firstValueFrom } from 'rxjs';

import { FloorplanApiService } from '../api/floorplan-api.service';
import {
  ApMode,
  Building,
  Credentials,
  Floor,
  GenerateRequest,
  Scope,
  Site,
} from '../api/models';

interface UiMessage {
  type: 'success' | 'info' | 'error';
  text: string;
}

interface FloorplanFormValue {
  host: string;
  username: string;
  password: string;
  search: string;
  siteId: string;
  buildingId: string;
  floorId: string;
  scope: Scope;
  apMode: ApMode;
  landscape: boolean;
}

@Component({
  selector: 'app-floorplan',
  imports: [
    ReactiveFormsModule,
    MatButtonModule,
    MatCardModule,
    MatCheckboxModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    ObAlertModule,
  ],
  templateUrl: './floorplan.html',
  styleUrl: './floorplan.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FloorplanComponent implements OnInit {
  private readonly api = inject(FloorplanApiService);
  private readonly fb = inject(NonNullableFormBuilder);

  readonly form = this.fb.group({
    host: ['', Validators.required],
    username: [''],
    password: [''],
    search: [''],
    siteId: [''],
    buildingId: [''],
    floorId: [''],
    scope: this.fb.control<Scope>('floor'),
    apMode: this.fb.control<ApMode>('both'),
    landscape: [false],
  });

  private readonly formValue = toSignal(this.form.valueChanges, {
    initialValue: this.form.getRawValue(),
  }) as AngularSignal<FloorplanFormValue>;

  readonly sites = signal<Site[]>([]);
  readonly loading = signal(false);
  readonly generating = signal(false);
  readonly message = signal<UiMessage | null>(null);

  readonly filteredSites = computed(() =>
    filterTree(this.sites(), this.formValue().search),
  );

  readonly selectedSite = computed<Site | null>(() => {
    const siteId = this.formValue().siteId;
    const sites = this.filteredSites();
    return sites.find(site => site.id === siteId) ?? sites[0] ?? null;
  });

  readonly buildings = computed(
    () => this.selectedSite()?.buildings ?? [],
  );

  readonly selectedBuilding = computed<Building | null>(() => {
    const buildingId = this.formValue().buildingId;
    const buildings = this.buildings();
    return (
      buildings.find(building => building.id === buildingId) ??
      buildings[0] ??
      null
    );
  });

  readonly floors = computed(
    () => this.selectedBuilding()?.floors ?? [],
  );

  readonly selectedFloor = computed<Floor | null>(() => {
    const floorId = this.formValue().floorId;
    const floors = this.floors();
    return floors.find(floor => floor.id === floorId) ?? floors[0] ?? null;
  });

  readonly canGenerate = computed(() => {
    switch (this.formValue().scope) {
      case 'site':
        return this.selectedSite() !== null;
      case 'building':
        return this.selectedBuilding() !== null;
      default:
        return this.selectedFloor() !== null;
    }
  });

  async ngOnInit(): Promise<void> {
    try {
      const config = await firstValueFrom(this.api.getConfig());
      this.form.patchValue({
        host: config.defaultHost,
        username: config.defaultUsername,
      });
    } catch {
      // The form stays editable; the user can enter the values manually.
    }
  }

  onSiteChange(siteId: string): void {
    const site = this.filteredSites().find(item => item.id === siteId);
    const building = site?.buildings[0];
    this.form.patchValue({
      siteId,
      buildingId: building?.id ?? '',
      floorId: building?.floors[0]?.id ?? '',
    });
  }

  onBuildingChange(buildingId: string): void {
    const building = this.buildings().find(item => item.id === buildingId);
    this.form.patchValue({
      buildingId,
      floorId: building?.floors[0]?.id ?? '',
    });
  }

  onFloorChange(floorId: string): void {
    this.form.patchValue({ floorId });
  }

  async loadFloors(): Promise<void> {
    if (this.loading()) {
      return;
    }
    this.loading.set(true);
    this.message.set(null);
    try {
      const response = await firstValueFrom(
        this.api.loadFloors(this.credentials()),
      );
      const tree = response.tree ?? [];
      this.sites.set(tree);

      const site = tree[0];
      const building = site?.buildings[0];
      this.form.patchValue({
        search: '',
        siteId: site?.id ?? '',
        buildingId: building?.id ?? '',
        floorId: building?.floors[0]?.id ?? '',
      });

      const buildingCount = tree.reduce(
        (total, item) => total + item.buildings.length,
        0,
      );
      const floorCount = tree.reduce(
        (total, item) =>
          total +
          item.buildings.reduce(
            (sum, b) => sum + b.floors.length,
            0,
          ),
        0,
      );
      this.message.set({
        type: 'success',
        text:
          `${tree.length} site(s), ${buildingCount} building(s), ` +
          `${floorCount} floor(s) loaded` +
          (response.mock ? ' (mock data).' : '.'),
      });
    } catch (error) {
      this.message.set({
        type: 'error',
        text: await this.describeError(error, 'Failed to load floors.'),
      });
    } finally {
      this.loading.set(false);
    }
  }

  async generate(): Promise<void> {
    if (!this.canGenerate() || this.generating()) {
      return;
    }
    this.generating.set(true);
    this.message.set({ type: 'info', text: 'Generating PDF…' });
    try {
      const value = this.formValue();
      const request: GenerateRequest = {
        ...this.credentials(),
        scope: value.scope,
        floorId: this.selectedFloor()?.id ?? '',
        buildingId: this.selectedBuilding()?.id ?? '',
        siteId: this.selectedSite()?.id ?? '',
        apMode: value.apMode,
        landscape: value.landscape,
      };
      const response = await firstValueFrom(this.api.generate(request));
      if (!response.body) {
        throw new Error('The server returned an empty PDF.');
      }
      this.download(
        response.body,
        filenameFrom(response.headers.get('Content-Disposition')),
      );
      this.message.set({
        type: 'success',
        text: 'PDF generated and downloaded.',
      });
    } catch (error) {
      this.message.set({
        type: 'error',
        text: await this.describeError(error, 'Generation failed.'),
      });
    } finally {
      this.generating.set(false);
    }
  }

  private credentials(): Credentials {
    const value = this.form.getRawValue();
    return {
      host: value.host.trim(),
      username: value.username.trim(),
      password: value.password,
    };
  }

  private download(blob: Blob, filename: string): void {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  private async describeError(
    error: unknown,
    fallback: string,
  ): Promise<string> {
    if (error instanceof HttpErrorResponse) {
      const payload: unknown = error.error;
      if (payload instanceof Blob) {
        try {
          const parsed = JSON.parse(await payload.text()) as {
            error?: string;
          };
          if (parsed.error) {
            return parsed.error;
          }
        } catch {
          // Not a JSON error body (e.g. a proxy error page).
        }
      } else if (
        payload !== null &&
        typeof payload === 'object' &&
        'error' in payload
      ) {
        const message = (payload as { error?: unknown }).error;
        if (typeof message === 'string') {
          return message;
        }
      }
      return error.message || fallback;
    }
    if (error instanceof Error && error.message) {
      return error.message;
    }
    return fallback;
  }
}

function filterTree(sites: Site[], query: string): Site[] {
  const term = query.trim().toLowerCase();
  if (!term) {
    return sites;
  }
  const result: Site[] = [];
  for (const site of sites) {
    if ((site.name ?? '').toLowerCase().includes(term)) {
      result.push(site);
      continue;
    }
    const buildings: Building[] = [];
    for (const building of site.buildings) {
      if ((building.name ?? '').toLowerCase().includes(term)) {
        buildings.push(building);
        continue;
      }
      const floors = building.floors.filter(floor =>
        (floor.name ?? '').toLowerCase().includes(term),
      );
      if (floors.length) {
        buildings.push({
          id: building.id,
          name: building.name,
          floors,
        });
      }
    }
    if (buildings.length) {
      result.push({ id: site.id, name: site.name, buildings });
    }
  }
  return result;
}

function filenameFrom(contentDisposition: string | null): string {
  const match = /filename\*=UTF-8''(.+)/.exec(contentDisposition ?? '');
  return match ? decodeURIComponent(match[1]) : 'floorplan.pdf';
}
