import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { ObMasterLayoutModule } from '@oblique/oblique';

@Component({
  selector: 'app-main-layout',
  imports: [RouterOutlet, ObMasterLayoutModule],
  templateUrl: './main-layout.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MainLayoutComponent {
  protected readonly year = new Date().getFullYear();
}
