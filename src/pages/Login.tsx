import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useAuth } from '@/providers/AuthProvider';
import { useI18n } from '@/providers/I18nProvider';

export default function Login() {
  const { t } = useI18n(); const { login } = useAuth();
  const [phone, setPhone] = useState(''); const [pin, setPin] = useState('');
  const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true); setError(null);
    const e = await login(phone, pin);
    if (e) setError(e === 'network' ? t('backendUnavailable') : e);
    setBusy(false);
  };
  return (
    <div className="mx-auto max-w-md space-y-5 p-6">
      <h1 className="text-3xl font-bold">{t('signIn')}</h1>
      <label className="block"><span className="font-semibold">{t('phoneNumber')}</span>
        <Input className="mt-2 h-14 text-xl" inputMode="numeric" autoComplete="tel" maxLength={15} value={phone} onChange={(e) => setPhone(e.target.value.replace(/[^\d+ ]/g, ''))} /></label>
      <label className="block"><span className="font-semibold">{t('pinLabel')}</span>
        <Input className="mt-2 h-14 text-xl tracking-widest" type="password" inputMode="numeric" autoComplete="current-password" maxLength={6} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} /></label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <Button className="h-14 w-full text-lg" disabled={busy || phone.replace(/\D/g, '').length < 10 || pin.length !== 6} onClick={submit}>{t('signIn')}</Button>
      <p className="text-center"><Link to="/welcome" className="underline">{t('newHere')}</Link></p>
    </div>
  );
}
