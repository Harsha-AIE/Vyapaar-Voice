import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.tsx';
import { ApiProvider } from '@/providers/ApiProvider';
import { I18nProvider } from '@/providers/I18nProvider';
import { ProfileProvider } from '@/providers/ProfileProvider';
import { Toaster } from '@/components/ui/toaster';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ApiProvider>
      <I18nProvider>
        <ProfileProvider>
          <App />
          <Toaster />
        </ProfileProvider>
      </I18nProvider>
    </ApiProvider>
  </StrictMode>,
);
