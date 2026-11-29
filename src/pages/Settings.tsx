import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useProfile } from '@/providers/ProfileProvider';
import { useSettings } from '@/hooks/useSettings';
import { useApiData } from '@/hooks/useApiData';
import { LANGUAGES } from '@/i18n/languages';
import { Switch } from '@/components/ui/switch';

export default function Settings() {
  const { api } = useApi(); const { t, language, setLanguage } = useI18n(); const { profile } = useProfile(); const { settings, setPlaybackEnabled } = useSettings();
  const health = useApiData(() => api.getHealth(), [api]);
  return (
    <div className="space-y-5"><h1 className="text-2xl font-bold">{t('settings')}</h1>
      <p>{t('businessName')}: <b>{profile.businessName}</b></p>
      <section><h2 className="mb-2 font-semibold">{t('preferredLanguage')}</h2><div className="flex flex-wrap gap-2">
        {LANGUAGES.map((l) => <button key={l.code} disabled={!l.available} aria-pressed={language === l.code} onClick={() => setLanguage(l.code)} className={`min-h-[48px] rounded-xl border px-4 ${language === l.code ? 'bg-primary text-primary-foreground' : ''} disabled:opacity-50`}>{l.nativeName}{!l.available && ` (${t('comingSoon')})`}</button>)}</div></section>
      <label className="flex items-center justify-between"><span>{t('playback')}</span><Switch checked={settings.playbackEnabled} onCheckedChange={setPlaybackEnabled} /></label>
      <p>{t('backendStatus')}: <b>{health.loading ? '…' : health.error ? t('notConnected') : t('connected')}</b></p>
      <p className="text-sm text-muted-foreground">{t('privacyText')}</p>
    </div>
  );
}
