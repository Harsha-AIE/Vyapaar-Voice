import { createContext, useContext, useMemo, type ReactNode } from 'react';
import type { ApiClient } from '@/services/api';
import { HttpApiClient } from '@/services/httpClient';

/** Live mode is the only runtime mode: all data comes from the backend; nothing is simulated. */
const ApiContext = createContext<{ api: ApiClient } | null>(null);

export function ApiProvider({ children }: { children: ReactNode }) {
  const api = useMemo<ApiClient>(() => new HttpApiClient(), []);
  return <ApiContext.Provider value={{ api }}>{children}</ApiContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useApi(): { api: ApiClient } {
  const ctx = useContext(ApiContext);
  if (!ctx) throw new Error('useApi must be used inside ApiProvider');
  return ctx;
}
