import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./layout/main-layout').then((m) => m.MainLayoutComponent),
    children: [
      {
        path: '',
        loadComponent: () => import('./floorplan/floorplan').then((m) => m.FloorplanComponent),
      },
    ],
  },
  {
    path: 'print/:token',
    loadComponent: () => import('./print-report/print-report').then((m) => m.PrintReportComponent),
  },
  { path: '**', redirectTo: '' },
];
