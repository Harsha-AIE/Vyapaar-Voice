import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from 'recharts';

export default function Dashboard() {
  const { api } = useApi(); const { t } = useI18n(); const { version } = useDataVersion();
  const { data, error, loading } = useApiData(() => api.getDashboard(), [api, version]);
  if (loading && !data) return <p role="status">…</p>;
  if (error || !data) return <p role="alert" className="text-red-700">{t('backendUnavailable')}</p>;
  const cards: [string, number][] = [[t('todaySales'), data.todaySales], [t('moneyReceived'), data.todayMoneyReceived], [t('todayExpenses'), data.todayExpenses], [t('outstandingCredit'), data.outstandingCredit], [t('cashSurplus'), data.recordedCashSurplus]];
  const empty = data.transactions.length === 0;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">{t('today')}</h1>
      <div className="grid grid-cols-2 gap-3">
        {cards.map(([label, v]) => <div key={label} className="rounded-xl border bg-card p-4"><p className="text-sm text-muted-foreground">{label}</p><p className="text-2xl font-bold">{formatMoney(v)}</p></div>)}
      </div>
      <div className="rounded-xl border bg-card p-4"><p className="text-sm text-muted-foreground">{t('returningCustomers')}</p><p className="text-2xl font-bold">{data.returningCustomers}</p></div>
      {!!data.lowStock?.length && (
        <div role="alert" className="rounded-xl border border-amber-400 bg-amber-50 p-3"><p className="font-semibold">{t('lowStock')}</p>
          <ul className="text-sm">{data.lowStock.map((p) => <li key={p.id}>{p.name}: {p.level} {p.unit}</li>)}</ul></div>)}
      {empty ? <div className="rounded-xl border border-dashed p-6 text-center"><p className="font-semibold">{t('tapToSpeak')}</p><p className="mt-2 text-sm text-muted-foreground">{t('examplesTitle')}: “{t('exSale')}”</p></div> : (
        <div className="h-48 rounded-xl border bg-card p-2" role="img" aria-label={t('weeklyChart')}>
          <ResponsiveContainer><BarChart data={data.weekly}><XAxis dataKey="day" /><Tooltip /><Bar dataKey="sales" name={t('salesLegend')} fill="#166534" /><Bar dataKey="expenses" name={t('expensesLegend')} fill="#b45309" /></BarChart></ResponsiveContainer>
        </div>)}
    </div>
  );
}
