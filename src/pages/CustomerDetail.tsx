import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Copy, MessageCircle, MessageSquare, Volume2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';
import { smsUrl, whatsappUrl } from '@/utils/share';
import { Player } from '@/services/player';
import type { LanguageCode, Reminder } from '@/types';

const player = new Player();

export default function CustomerDetail() {
  const { id = '' } = useParams(); const { api } = useApi(); const { t, language } = useI18n(); const { version } = useDataVersion();
  const { data, error, refresh } = useApiData(() => api.getCustomer(id), [api, id, version]);
  const [phone, setPhone] = useState<string | null>(null);
  const [rem, setRem] = useState<Reminder | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  if (error) return <p role="alert" className="text-red-700">{t('customerNotFound')}</p>;
  if (!data) return <p role="status">…</p>;

  const savePhone = async () => { const r = await api.patchCustomer(id, { phone: phone ?? '' }); if (r.ok) { setMsg(null); setPhone(null); void refresh(); } else setMsg(r.error); };
  const prepare = async () => { const r = await api.prepareReminder(id, language); if (r.ok) { setRem(r.value); setMsg(null); } else setMsg(r.error); };
  const listen = async () => { if (!rem) return; const s = await api.synthesizeSpeech(rem.text, rem.language as LanguageCode); if (s.ok) void player.play(api, s.value.audio_url); else setMsg(s.error); };
  // Opening a share sheet is all we can know. We record "share started", never "sent" or "delivered".
  const share = async (channel: 'whatsapp' | 'sms' | 'copy') => {
    if (!rem) return;
    const r = await api.markShareInitiated(rem.id, channel); if (r.ok) setRem(r.value);
    if (channel === 'copy') { try { await navigator.clipboard.writeText(rem.text); } catch { setMsg(t('copyFailed')); } }
    else if (channel === 'whatsapp') window.open(whatsappUrl(data.phone, rem.text), '_blank', 'noopener');
    else window.location.href = smsUrl(data.phone, rem.text);
  };

  return (
    <div className="space-y-4"><Link to="/customers" className="text-sm underline">{t('back')}</Link>
      <h1 className="text-2xl font-bold">{data.name}</h1>
      <p>{t('outstanding')}: <b>{formatMoney(data.outstandingBalance)}</b> · {t('visits')}: {data.visitCount} · {t('totalPurchases')}: {formatMoney(data.totalPurchases)}</p>

      <section className="space-y-2 rounded-xl border bg-card p-3">
        <label className="block text-sm">{t('phoneNumber')} ({t('optional')})
          <div className="mt-1 flex gap-2"><Input className="h-11" inputMode="numeric" maxLength={15} value={phone ?? data.phone ?? ''} onChange={(e) => setPhone(e.target.value.replace(/[^\d+ ]/g, ''))} />
            <Button className="h-11" disabled={phone === null} onClick={savePhone}>{t('save')}</Button></div></label>
      </section>

      {data.outstandingBalance > 0 && (
        <section className="space-y-2 rounded-xl border bg-card p-3">
          {!rem ? <Button className="h-12 w-full" onClick={prepare}>{t('prepareReminder')}</Button> : (<>
            <p className="rounded-lg bg-muted p-3">{rem.text}</p>
            <p className="text-xs text-muted-foreground" role="status">{rem.status === 'prepared' ? t('reminderPrepared') : t('shareStarted')}</p>
            <div className="grid grid-cols-2 gap-2">
              <Button variant="outline" className="h-12 gap-2" onClick={listen}><Volume2 aria-hidden />{t('listen')}</Button>
              <Button variant="outline" className="h-12 gap-2" onClick={() => share('copy')}><Copy aria-hidden />{t('copyText')}</Button>
              <Button className="h-12 gap-2" onClick={() => share('whatsapp')}><MessageCircle aria-hidden />{t('shareWhatsapp')}</Button>
              <Button className="h-12 gap-2" onClick={() => share('sms')}><MessageSquare aria-hidden />{t('shareSms')}</Button>
            </div></>)}
        </section>)}
      {msg && <p role="alert" className="text-sm text-red-700">{msg}</p>}
      <ul className="space-y-2">{data.transactions.map((x) => <li key={x.id} className="flex justify-between rounded-xl border bg-card p-3"><span>{t(x.type === 'customer_payment' ? 'payment' : x.type)} · {new Date(x.createdAt).toLocaleDateString()}</span><b>{formatMoney(x.amount)}</b></li>)}</ul>
    </div>
  );
}
