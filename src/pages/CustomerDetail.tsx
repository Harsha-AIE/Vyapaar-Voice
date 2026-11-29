import { Link, useParams } from 'react-router-dom';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';

export default function CustomerDetail() {
  const { id = '' } = useParams(); const { api } = useApi(); const { t } = useI18n(); const { version } = useDataVersion();
  const { data, error } = useApiData(() => api.getCustomer(id), [api, id, version]);
  if (error) return <p role="alert" className="text-red-700">{t('customerNotFound')}</p>;
  if (!data) return <p role="status">…</p>;
  return (
    <div className="space-y-3"><Link to="/customers" className="text-sm underline">{t('back')}</Link>
      <h1 className="text-2xl font-bold">{data.name}</h1>
      <p>{t('outstanding')}: <b>{formatMoney(data.outstandingBalance)}</b> · {t('visits')}: {data.visitCount} · {t('totalPurchases')}: {formatMoney(data.totalPurchases)}</p>
      <ul className="space-y-2">{data.transactions.map((x) => <li key={x.id} className="flex justify-between rounded-xl border bg-card p-3"><span>{t(x.type === 'customer_payment' ? 'payment' : x.type)} · {new Date(x.createdAt).toLocaleDateString()}</span><b>{formatMoney(x.amount)}</b></li>)}</ul>
    </div>
  );
}
