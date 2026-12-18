import {
  ApplicationConfig,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { provideObliqueConfiguration } from '@oblique/oblique';

import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(),
    provideRouter(routes),
    provideObliqueConfiguration({
      accessibilityStatement: {
        applicationName: 'Catalyst Center Floorplan PDF',
        createdOn: new Date(2026, 0, 1),
        conformity: 'none',
        applicationOperator:
          'Federal Office of Information Technology, Systems and Telecommunication (FOITT)',
        contact: [{ email: 'oblique@bit.admin.ch' }],
      },
      translate: {
        additionalFiles: [],
        locales: {
          locales: ['en'],
          defaultLanguage: 'en',
          disabled: false,
          languages: { en: 'English' },
        },
      },
    }),
  ],
};
