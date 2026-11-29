import { useState } from 'react';
import { Undo2 } from 'lucide-react';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';
import type { TransactionType } from '@/types';

export default function Transactions() {
  const { api } = useApi(); const { t } = useI18n(); const { version } = useDataVersion();
  const [filter, setFilter] = useState<'all' | TransactionType>('all');
  const { bump } = useDataVersion();
  const [reverseError, setReverseError] = useState<string | null>(null);
  const { data, error } = useApiData(() => api.getTransactions(), [api, version]);
  const reverse = async (id: string) => {
    if (!window.confirm(t('reverseAsk'))) return;
    const r = await api.reverseTransaction(id);
    if (r.ok) { setReverseError(null); bump(); } else setReverseError(r.error);
  };
  if (error) return <p role="alert" className="text-red-700">{t('backendUnavailable')}</p>;
  const rows = (data ?? []).filter((x) => filter === 'all' || x.type === filter);
  const tabs: ['all' | TransactionType, string][] = [['all', t('all')], ['sale', t('sale')], ['expense', t('expense')], ['customer_payment', t('payment')]];
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">{t('transactions')}</h1>
      <div role="tablist" className="flex gap-2 overflow-x-auto">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={filter === k} onClick={() => setFilter(k)} className={`min-h-[44px] rounded-full border px-4 ${filter === k ? 'bg-primary text-primary-foreground' : ''}`}>{l}</button>)}</div>
      {rows.length === 0 && <p className="py-8 text-center text-muted-foreground">{t('noTransactions')}</p>}
      <ul className="space-y-2">{rows.map((x) => (
        <li key={x.id} className="flex justify-between rounded-xl border bg-card p-3">
          <div><p className="font-semibold">{t(x.type === 'customer_payment' ? 'payment' : x.type)}{x.customerName ? ` · ${x.customerName}` : ''}</p><p className="text-xs text-muted-foreground">{new Date(x.createdAt).toLocaleString()}</p></div>
          <div className="flex items-center gap-2"><p className="font-bold">{x.type === 'expense' ? '−' : '+'}{formatMoney(x.amount)}</p>
            <button onClick={() => reverse(x.id)} aria-label={t('reverse')} className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border"><Undo2 className="h-5 w-5" aria-hidden /></button></div>
        </li>))}</ul>
      {reverseError && <p role="alert" className="text-sm text-red-700">{reverseError}</p>}
    </div>
  );
}
