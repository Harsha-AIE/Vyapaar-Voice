import { Link } from 'react-router-dom';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';

export default function Customers() {
  const { api } = useApi(); const { t } = useI18n(); const { version } = useDataVersion();
  const { data, error } = useApiData(() => api.getCustomers(), [api, version]);
  if (error) return <p role="alert" className="text-red-700">{t('backendUnavailable')}</p>;
  return (
    <div className="space-y-3"><h1 className="text-2xl font-bold">{t('customers')}</h1>
      {data?.length === 0 && <p className="py-8 text-center text-muted-foreground">{t('noCustomers')}</p>}
      <ul className="space-y-2">{data?.map((c) => (
        <li key={c.id}><Link to={`/customers/${c.id}`} className="flex min-h-[56px] items-center justify-between rounded-xl border bg-card p-3">
          <div><p className="font-semibold">{c.name}</p>{c.isReturning && <p className="text-xs text-primary">{t('returning')}</p>}</div>
          <p className={c.outstandingBalance > 0 ? 'font-bold text-amber-700' : ''}>{c.outstandingBalance > 0 ? `${t('outstanding')}: ${formatMoney(c.outstandingBalance)}` : t('noOutstanding')}</p>
        </Link></li>))}</ul>
    </div>
  );
}
