import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Mic, Square, Volume2, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useSettings, speak } from '@/hooks/useSettings';
import { useVoiceSession } from '@/hooks/useVoiceSession';
import { LANGUAGES } from '@/i18n/languages';
import { useDataVersion } from '@/components/layout/Layout';

const STATE_KEY: Record<string, string> = {
  requesting_permission: 'requestingPermission', listening: 'listening', recording: 'recording', processing_audio: 'processingAudio',
  understanding: 'understanding', asking_missing_info: 'askingMissingInfo', awaiting_confirmation: 'awaitingConfirmation',
  speaking: 'speaking', success: 'success', error: 'somethingWrong',
};

/** Global mic + conversation sheet. Half-duplex: playback is stopped before recording starts. */
export function VoiceAssistant() {
  const { api } = useApi();
  const { t, language, setLanguage } = useI18n();
  const navigate = useNavigate();
  const { settings } = useSettings();
  const { bump } = useDataVersion();
  const v = useVoiceSession(api, language);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const spokenFor = useRef<string | null>(null);

  const stopPlayback = () => { audioRef.current?.pause(); audioRef.current = null; window.speechSynthesis?.cancel(); };

  // Data refresh and UI actions depend only on the backend result, never on audio playback.
  const handledFor = useRef<string | null>(null);
  useEffect(() => {
    const turn = v.turn;
    if (!turn || handledFor.current === turn.turnId) return;
    handledFor.current = turn.turnId;
    if (turn.committedTransactionId) bump();
    if (turn.uiAction?.type === 'navigate') navigate(turn.uiAction.to);
    if (turn.uiAction?.type === 'language') setLanguage(turn.uiAction.code);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [v.turn]);

  useEffect(() => {
    const turn = v.turn;
    if (!turn || spokenFor.current === turn.turnId || !settings.playbackEnabled) return;
    spokenFor.current = turn.turnId;
    if (turn.audioUrl) { stopPlayback(); const a = new Audio(turn.audioUrl); audioRef.current = a; void a.play().catch(() => {}); }
    else if (turn.assistantText && turn.state !== 'error') {
      // Clearly a fallback: browser voice, not backend-generated speech.
      speak(turn.assistantText, language, LANGUAGES.find((l) => l.code === language)?.speechTag ?? 'en-IN');
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [v.turn]);

  const recording = v.state === 'recording';
  // Sarvam's REST speech-to-text accepts up to 30 s: stop automatically before that.
  useEffect(() => {
    if (v.state !== 'recording') return;
    const id = window.setTimeout(() => { void v.stopAndSubmit(); }, 28000);
    return () => window.clearTimeout(id);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [v.state]);

  const onMic = async () => { stopPlayback(); if (!v.open) v.openVoice('mic'); if (recording) await v.stopAndSubmit(); else await v.startListening(); };

  return (
    <>
      {v.open && (
        <section role="dialog" aria-label={t('speakToManage')} className="fixed inset-x-0 bottom-20 z-40 mx-auto max-w-2xl rounded-t-2xl border bg-card p-4 shadow-xl">
          <div className="flex items-start justify-between">
            <p aria-live="polite" className="font-semibold">{t(STATE_KEY[v.state] ?? 'tapToSpeak')}</p>
            <Button variant="ghost" size="icon" aria-label={t('cancel')} onClick={() => { stopPlayback(); v.closeVoice(); }}><X /></Button>
          </div>
          {recording && <div className="my-2 flex h-10 items-end gap-0.5" aria-hidden>{v.bars.map((b, i) => <span key={i} className="w-1 rounded bg-primary" style={{ height: `${Math.max(4, b * 100)}%` }} />)}</div>}
          {v.micError && <p role="alert" className="text-sm text-red-700">{t(v.micError)}</p>}
          {v.turn?.transcript && <p className="mt-2 text-sm"><span className="text-muted-foreground">{t('transcript')}: </span>{v.turn.transcript}</p>}
          {v.turn?.assistantText && <p className="mt-2 text-lg">{v.turn.assistantText === 'backendUnavailable' ? t('backendUnavailable') : v.turn.assistantText}</p>}
          {v.turn?.error && <p role="alert" className="mt-1 text-sm text-red-700">{v.turn.error}</p>}
          {v.turn && !v.turn.audioUrl && v.turn.assistantText && v.turn.state !== 'error' && <p className="text-xs text-muted-foreground">{t('browserVoice')}</p>}
          {v.turn?.understanding === 'rules' && <p className="text-xs text-muted-foreground">{t('rulesMode')}</p>}
          {v.slowProcessing && <p className="text-sm">{t('slowProcessing')}</p>}
          <div className="mt-3 flex flex-wrap gap-2">
            {v.turn?.requiresConfirmation && (<>
              <Button className="min-h-[48px] flex-1" disabled={v.busy} onClick={() => v.submitControl('confirm')}>{t('confirm')}</Button>
              <Button variant="outline" className="min-h-[48px] flex-1" disabled={v.busy} onClick={() => v.submitControl('cancel')}>{t('cancel')}</Button>
            </>)}
            {v.turn?.assistantText && <Button variant="outline" aria-label={t('replay')} className="min-h-[48px]" onClick={() => { if (v.turn?.audioUrl) void new Audio(v.turn.audioUrl).play(); else speak(v.turn!.assistantText, language, LANGUAGES.find((l) => l.code === language)?.speechTag ?? 'en-IN'); }}><Volume2 /></Button>}
          </div>
        </section>
      )}
      <Button onClick={onMic} disabled={v.busy} aria-label={recording ? t('done') : t('tapToSpeak')}
        className="fixed bottom-24 right-4 z-50 h-16 w-16 rounded-full shadow-lg">
        {recording ? <Square className="h-7 w-7" /> : <Mic className="h-7 w-7" />}
      </Button>
    </>
  );
}
