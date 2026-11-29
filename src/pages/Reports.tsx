import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';

export default function Reports() {
  const { api } = useApi(); const { t } = useI18n(); const { version } = useDataVersion();
  const { data, error } = useApiData(() => api.getReportsSummary(), [api, version]);
  if (error) return <p role="alert" className="text-red-700">{t('backendUnavailable')}</p>;
  if (!data) return <p role="status">…</p>;
  const rows: [string, string][] = [[t('totalSales'), formatMoney(data.totalSales)], [t('totalReceived'), formatMoney(data.totalReceived)], [t('totalExpenses'), formatMoney(data.totalExpenses)], [t('outstandingCredit'), formatMoney(data.outstandingCredit)], [t('cashSurplus'), formatMoney(data.recordedCashSurplus)], [t('uniqueCustomers'), String(data.uniqueCustomers)], [t('returningCustomers'), String(data.returningCustomers)]];
  return (<div className="space-y-3"><h1 className="text-2xl font-bold">{t('insights')}</h1>
    <dl className="divide-y rounded-xl border bg-card">{rows.map(([k, v]) => <div key={k} className="flex justify-between p-3"><dt>{k}</dt><dd className="font-bold">{v}</dd></div>)}</dl>
    <p className="text-xs text-muted-foreground">{t('cashSurplusNote')}</p></div>);
}
