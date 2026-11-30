import { createContext, useContext, useEffect, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { BarChart3, Home, Package, Receipt, Settings as Cog, Users } from 'lucide-react';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { VoiceAssistant } from '@/components/voice/VoiceAssistant';

const RefreshCtx = createContext<{ version: number; bump: () => void }>({ version: 0, bump: () => {} });
// eslint-disable-next-line react-refresh/only-export-components
export const useDataVersion = () => useContext(RefreshCtx);

const NAV = [
  { to: '/', icon: Home, key: 'today', end: true },
  { to: '/transactions', icon: Receipt, key: 'transactions' },
  { to: '/customers', icon: Users, key: 'customers' },
  { to: '/inventory', icon: Package, key: 'inventory' },
  { to: '/reports', icon: BarChart3, key: 'insights' },
  { to: '/settings', icon: Cog, key: 'settings' },
];

export function Layout() {
  const { t } = useI18n();
  const { api } = useApi();
  const [version, setVersion] = useState(0);
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    let alive = true;
    const ping = async () => { const r = await api.getHealth(); if (alive) setOffline(!r.ok); };
    void ping(); const id = window.setInterval(ping, 15000);
    return () => { alive = false; window.clearInterval(id); };
  }, [api]);
  return (
    <RefreshCtx.Provider value={{ version, bump: () => setVersion((v) => v + 1) }}>
      <div className="min-h-screen bg-background pb-32">
        {offline && <div role="alert" className="bg-red-700 px-4 py-2 text-center text-sm text-white">{t('backendUnavailable')}</div>}
        <main className="mx-auto max-w-2xl p-4"><Outlet /></main>
        <VoiceAssistant />
        <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-30 border-t bg-card">
          <ul className="mx-auto flex max-w-2xl justify-around">
            {NAV.map(({ to, icon: Icon, key, end }) => (
              <li key={to}>
                <NavLink to={to} end={end} className={({ isActive }) => `flex min-h-[56px] min-w-[52px] flex-col items-center justify-center gap-1 px-2 text-xs ${isActive ? 'font-bold text-primary underline' : 'text-muted-foreground'}`}>
                  <Icon className="h-6 w-6" aria-hidden /><span>{t(key)}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </RefreshCtx.Provider>
  );
}
