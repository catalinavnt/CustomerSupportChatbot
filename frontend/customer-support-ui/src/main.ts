import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app';
import { API_BASE_URL } from './app/api-config';

async function startApp() {
  const response = await fetch(new URL('config.json', document.baseURI), {
    cache: 'no-store',
  });

  if (!response.ok) {
    throw new Error(`Could not load config.json (${response.status}).`);
  }

  const { apiBaseUrl } = await response.json();

  if (typeof apiBaseUrl !== 'string' || !apiBaseUrl.trim()) {
    throw new Error('config.json must contain apiBaseUrl.');
  }

  await bootstrapApplication(App, {
    ...appConfig,
    providers: [
      ...appConfig.providers,
      {
        provide: API_BASE_URL,
        useValue: apiBaseUrl.trim().replace(/\/+$/, ''),
      },
    ],
  });
}

startApp().catch((error) => console.error(error));