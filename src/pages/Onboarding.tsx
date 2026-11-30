import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Mic, Square, Volume2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useApi } from '@/providers/ApiProvider';
import { useAuth } from '@/providers/AuthProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useMicRecorder } from '@/hooks/useMicRecorder';
import { Player } from '@/services/player';
import { LANGUAGES } from '@/i18n/languages';

type Step = 'language' | 'name' | 'account';

/** Voice-first onboarding: language and shop name can be spoken; every step also works by tapping/typing. */
export default function Onboarding() {
  const { api } = useApi(); const { t, language, setLanguage } = useI18n(); const { register } = useAuth(); const nav = useNavigate();
  const mic = useMicRecorder();
  const player = useRef(new Player());
  const [step, setStep] = useState<Step>('language');
  const [promptUrl, setPromptUrl] = useState<string | null>(null);
  const [heard, setHeard] = useState<{ transcript: string; name: string } | null>(null);
  const [name, setName] = useState(''); const [phone, setPhone] = useState(''); const [pin, setPin] = useState('');
  const [note, setNote] = useState<string | null>(null); const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);

  const speak = useCallback((url: string | null) => { if (url) void player.current.play(api, url); }, [api]);

  // Spoken instruction for the current step (autoplay may be blocked until the first tap; the speaker button always works).
  useEffect(() => {
    if (step === 'account') { setPromptUrl(null); return; }
    let alive = true;
    void api.onboardingPrompt(step, language).then((r) => { if (alive && r.ok) { setPromptUrl(r.value.audio_url); speak(r.value.audio_url); } });
    return () => { alive = false; player.current.stop(); };
  }, [api, step, language, speak]);

  const recording = mic.status === 'recording';
  const toggleMic = async (kind: 'language' | 'name') => {
    setError(null); setNote(null); player.current.stop();
    if (!recording) { if (await mic.ensurePermission()) await mic.startRecording(); return; }
    const blob = await mic.stopRecording(); if (!blob) return;
    setBusy(true);
    const r = await api.onboardingListen(kind, language, blob);
    setBusy(false);
    if (!r.ok) { setError(r.kind === 'network' ? t('backendUnavailable') : r.error); return; }
    if (r.value.error) { setNote(r.value.assistant_text); return; }
    if (kind === 'language' && r.value.language) {
      if (LANGUAGES.some((l) => l.code === r.value.language && l.available)) { setLanguage(r.value.language); setStep('name'); }
    } else if (kind === 'name' && r.value.business_name) setHeard({ transcript: r.value.transcript ?? '', name: r.value.business_name });
  };

  const create = async () => {
    setBusy(true); setError(null);
    const e = await register({ phone, pin, businessName: name.trim(), language });
    setBusy(false);
    if (e) { setError(e === 'network' ? t('backendUnavailable') : e); return; }
    void api.onboardingPrompt('welcome', language, name.trim()).then((r) => { if (r.ok) speak(r.value.audio_url); });
    nav('/');
  };

  const MicButton = ({ kind, label }: { kind: 'language' | 'name'; label: string }) => (
    <Button type="button" disabled={busy} onClick={() => void toggleMic(kind)} className="h-20 w-full gap-3 text-lg" aria-label={label}>
      {recording ? <Square className="h-8 w-8" aria-hidden /> : <Mic className="h-8 w-8" aria-hidden />}{recording ? t('done') : label}
    </Button>
  );

  return (
    <div className="mx-auto max-w-md space-y-5 p-6">
      <div className="flex items-center justify-between"><h1 className="text-3xl font-bold">{t('appName')}</h1>
        {promptUrl && <Button variant="outline" size="icon" className="h-12 w-12" aria-label={t('listen')} onClick={() => speak(promptUrl)}><Volume2 /></Button>}</div>
      <p>{t('tagline')}</p>

      {step === 'language' && (<>
        <h2 className="font-semibold">{t('chooseLanguage')}</h2>
        <div className="grid grid-cols-2 gap-2">{LANGUAGES.filter((l) => l.available).map((l) => (
          <button key={l.code} aria-pressed={language === l.code} onClick={() => { setLanguage(l.code); setStep('name'); }}
            className={`min-h-[56px] rounded-xl border text-lg ${language === l.code ? 'bg-primary text-primary-foreground' : ''}`}>{l.nativeName}</button>))}</div>
        <MicButton kind="language" label={t('sayLanguage')} />
      </>)}

      {step === 'name' && (<>
        <h2 className="font-semibold">{t('businessNameLead')}</h2>
        {!heard ? <MicButton kind="name" label={t('sayShopName')} /> : (
          <div className="space-y-3 rounded-xl border bg-card p-4">
            <p className="text-sm text-muted-foreground">{t('heardName')}</p><p className="text-2xl font-bold">{heard.name}</p>
            <div className="flex gap-2"><Button className="h-14 flex-1" onClick={() => { setName(heard.name); setStep('account'); }}>{t('looksRight')}</Button>
              <Button variant="outline" className="h-14 flex-1" onClick={() => setHeard(null)}>{t('tryAgain')}</Button></div>
          </div>)}
        <label className="block text-sm"><span>{t('orType')}</span>
          <Input className="mt-1 h-12" value={name} placeholder={t('businessNamePlaceholder')} onChange={(e) => setName(e.target.value)} /></label>
        <div className="flex gap-2"><Button variant="outline" className="h-12" onClick={() => setStep('language')}>{t('back')}</Button>
          <Button className="h-12 flex-1" disabled={!name.trim()} onClick={() => setStep('account')}>{t('next')}</Button></div>
      </>)}

      {step === 'account' && (<>
        <h2 className="font-semibold">{t('accountDetails')} · {name}</h2>
        <label className="block"><span className="font-semibold">{t('phoneNumber')}</span>
          <Input className="mt-2 h-14 text-xl" inputMode="numeric" autoComplete="tel" maxLength={15} value={phone} onChange={(e) => setPhone(e.target.value.replace(/[^\d+ ]/g, ''))} /></label>
        <label className="block"><span className="font-semibold">{t('pinLabel')}</span>
          <Input className="mt-2 h-14 text-xl tracking-widest" type="password" inputMode="numeric" autoComplete="new-password" maxLength={6} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} /></label>
        <p className="text-xs text-muted-foreground">{t('pinHint')}</p>
        <div className="flex gap-2"><Button variant="outline" className="h-14" onClick={() => setStep('name')}>{t('back')}</Button>
          <Button className="h-14 flex-1 text-lg" disabled={busy || phone.replace(/\D/g, '').length < 10 || pin.length !== 6} onClick={create}>{t('createAccount')}</Button></div>
      </>)}

      {mic.error && <p role="alert" className="text-red-700">{t(mic.error)}</p>}
      {note && <p role="status" className="text-amber-800">{note}</p>}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <p className="text-center"><Link to="/login" className="underline">{t('haveAccount')}</Link></p>
    </div>
  );
}
