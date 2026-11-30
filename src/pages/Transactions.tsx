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
  const exportCsv = () => {
    const cell = (value: unknown) => { const v = String(value ?? ''); return '"' + (/^[=+@\-\t\r]/.test(v) ? "'" + v : v).replace(/"/g, '""') + '"'; };
    const csv = [['Date', 'Type', 'Customer', 'Note', 'Amount (INR)', 'Received (INR)'], ...rows.map(x => [x.createdAt, x.type, x.customerName, x.note, x.amount, x.amountReceived])].map(r=>r.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a'); a.href = url; a.download = 'vyaparvoice-transactions.csv'; a.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const tabs: ['all' | TransactionType, string][] = [['all', t('all')], ['sale', t('sale')], ['expense', t('expense')], ['customer_payment', t('payment')]];
  return (
    <div className="space-y-3">
      <div className="flex justify-between items-center gap-2"><h1 className="text-2xl font-bold">{t('transactions')}</h1><button className="rounded-lg border px-3 py-2 text-sm" disabled={!rows.length} onClick={exportCsv}>Export CSV</button></div>
      <div role="tablist" className="flex gap-2 overflow-x-auto">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={filter === k} onClick={() => setFilter(k)} className={`min-h-[44px] rounded-full border px-4 ${filter === k ? 'bg-primary text-primary-foreground' : ''}`}>{l}</button>)}</div>
      {rows.length === 0 && <p className="py-8 text-center text-muted-foreground">{t('noTransactions')}</p>}
      <ul className="space-y-2">{rows.map((x) => (
        <li key={x.id} className="flex justify-between rounded-xl border bg-card p-3">
          <div><p className="font-semibold">{t(x.type === 'customer_payment' ? 'payment' : x.type)}{x.customerName ? ` · ${x.customerName}` : ''}</p><p className="text-xs text-muted-foreground">{new Date(x.createdAt).toLocaleString()}</p>{x.note && <p className="text-sm">{x.note}</p>}{x.items?.map((it, i) => <p key={i} className="text-xs">{it.name} · {it.quantity} {it.unit}{it.lineTotal == null ? "" : ` · ${formatMoney(it.lineTotal)}`}</p>)}{x.type === "sale" && x.amountReceived != null && <p className="text-xs">Paid {formatMoney(x.amountReceived)}{x.amount > x.amountReceived && ` · Due ${formatMoney(x.amount - x.amountReceived)}`}</p>}</div>
          <div className="flex items-center gap-2"><p className="font-bold">{x.type === 'expense' ? '−' : '+'}{formatMoney(x.amount)}</p>
            <button onClick={() => reverse(x.id)} aria-label={t('reverse')} className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border"><Undo2 className="h-5 w-5" aria-hidden /></button></div>
        </li>))}</ul>
      {reverseError && <p role="alert" className="text-sm text-red-700">{reverseError}</p>}
    </div>
  );
}
