import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useI18n } from '@/providers/I18nProvider';
import { useProfile } from '@/providers/ProfileProvider';
import { LANGUAGES } from '@/i18n/languages';

export default function Onboarding() {
  const { t, language, setLanguage } = useI18n(); const { setBusinessName, completeOnboarding } = useProfile(); const nav = useNavigate();
  const [name, setName] = useState('');
  return (
    <div className="mx-auto max-w-md space-y-5 p-6"><h1 className="text-3xl font-bold">{t('appName')}</h1><p>{t('tagline')}</p>
      <h2 className="font-semibold">{t('chooseLanguage')}</h2>
      <div className="grid grid-cols-2 gap-2">{LANGUAGES.map((l) => <button key={l.code} disabled={!l.available} aria-pressed={language === l.code} onClick={() => setLanguage(l.code)} className={`min-h-[56px] rounded-xl border text-lg ${language === l.code ? 'bg-primary text-primary-foreground' : ''} disabled:opacity-50`}>{l.nativeName}</button>)}</div>
      <label className="block"><span className="font-semibold">{t('businessNameLead')}</span><Input className="mt-2 h-12" value={name} onChange={(e) => setName(e.target.value)} placeholder={t('businessNamePlaceholder')} /></label>
      <Button className="h-14 w-full text-lg" disabled={!name.trim()} onClick={() => { setBusinessName(name); completeOnboarding(); nav('/'); }}>{t('startUsing')}</Button>
    </div>
  );
}
