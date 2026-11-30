import { useEffect, useRef, useState } from 'react';
import { Input } from '@/components/ui/input';
import { useNavigate } from 'react-router-dom';
import { CloudOff, Mic, Square, Volume2, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useSettings, speak } from '@/hooks/useSettings';
import { useVoiceSession } from '@/hooks/useVoiceSession';
import { useOfflineQueue } from '@/hooks/useOfflineQueue';
import { LANGUAGES } from '@/i18n/languages';
import { useDataVersion } from '@/components/layout/Layout';
import { Player } from '@/services/player';
import { clearConversation, defaultStore, loadConversation } from '@/services/offlineQueue';

const STATE_KEY: Record<string, string> = {
  requesting_permission: 'requestingPermission', listening: 'listening', recording: 'recording', processing_audio: 'processingAudio',
  understanding: 'understanding', asking_missing_info: 'askingMissingInfo', awaiting_confirmation: 'awaitingConfirmation',
  speaking: 'speaking', success: 'success', error: 'somethingWrong',
};
const SENTINELS: Record<string, string> = { backendUnavailable: 'backendUnavailable', queuedOffline: 'queuedOffline', sessionExpired: 'sessionExpired' };

/** Global mic + conversation sheet. Half-duplex: playback is stopped before recording starts. */
export function VoiceAssistant() {
  const { api } = useApi();
  const { t, language, setLanguage } = useI18n();
  const { settings } = useSettings();
  const { bump } = useDataVersion();
  const navigate = useNavigate();
  const v = useVoiceSession(api, language);
  const player = useRef(new Player());
  const [typed, setTyped] = useState('');
  const spokenFor = useRef<string | null>(null);
  const handledFor = useRef<string | null>(null);
  const speechTag = LANGUAGES.find((l) => l.code === language)?.speechTag ?? 'en-IN';

  // A queued recording/confirmation that finally reached the server is shown like any other turn.
  const queue = useOfflineQueue(api, (r) => { if (!v.open) v.openVoice('queue'); v.acceptResponse(r); });

  // Resume an interrupted conversation after a reload (server tells us whether it is still pending).
  useEffect(() => {
    let alive = true;
    void (async () => {
      const saved = await loadConversation(defaultStore).catch(() => undefined);
      if (!saved || !alive) return;
      const r = await api.getVoiceSession(saved.sessionId);
      if (!alive) return;
      if (r.ok && !r.value.expired && (r.value.state === 'awaiting_confirmation' || r.value.state === 'asking_missing_info')) {
        v.openVoice('resume'); v.restore(saved.sessionId, r.value);
      } else if (!(r.ok === false && r.kind === 'network')) void clearConversation(defaultStore);
    })();
    return () => { alive = false; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api]);

  // Data refresh and UI actions depend only on the backend result, never on audio playback.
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
    if (!turn || spokenFor.current === turn.turnId || !settings.playbackEnabled || turn.queued || turn.turnId === 'restored') return;
    spokenFor.current = turn.turnId;
    if (turn.audioUrl) void player.current.play(api, turn.audioUrl);
    else if (turn.assistantText && turn.state !== 'error' && !SENTINELS[turn.assistantText]) speak(turn.assistantText, language, speechTag);  // labelled browser-voice fallback
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [v.turn]);

  const recording = v.state === 'recording';
  // Sarvam's REST speech-to-text accepts up to 30 s: stop automatically before that.
  useEffect(() => {
    if (!recording) return;
    const id = window.setTimeout(() => { void v.stopAndSubmit(); }, 28000);
    return () => window.clearTimeout(id);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recording]);

  const onMic = async () => { player.current.stop(); if (!v.open) v.openVoice('mic'); if (recording) await v.stopAndSubmit(); else await v.startListening(); };
  const unfinished = !!v.turn && (v.turn.requiresConfirmation || v.turn.state === 'asking_missing_info');
  const onClose = () => {
    player.current.stop();
    const sid = v.getSessionId();
    if (unfinished && sid) { void api.cancelVoiceSession(sid); void clearConversation(defaultStore); }   // closing = cancelling the pending entry
    v.closeVoice();
  };
  const replay = () => {
    const turn = v.turn; if (!turn) return;
    if (turn.audioUrl) void player.current.play(api, turn.audioUrl); else speak(turn.assistantText, language, speechTag);
  };
  const text = (s: string) => (SENTINELS[s] ? t(SENTINELS[s]) : s);

  return (
    <>
      {queue.items.length > 0 && (
        <div role="status" className="fixed inset-x-0 bottom-[72px] z-40 mx-auto flex max-w-2xl items-center gap-2 bg-amber-100 px-3 py-2 text-sm text-amber-950">
          <CloudOff className="h-5 w-5 shrink-0" aria-hidden />
          <span className="flex-1">{t('pendingWaiting')}: {queue.items.length}{queue.failed > 0 ? ` (${queue.failed} ${t('failedItems')})` : ''}</span>
          <Button size="sm" disabled={queue.flushing} onClick={() => void queue.retryNow()}>{t('retryNow')}</Button>
          <Button size="sm" variant="outline" onClick={() => void queue.discardAll()}>{t('discard')}</Button>
        </div>
      )}
      {v.open && (
        <section role="dialog" aria-label={t('speakToManage')} className="fixed inset-x-0 bottom-20 z-40 mx-auto max-w-2xl rounded-t-2xl border bg-card p-4 shadow-xl">
          <div className="flex items-start justify-between">
            <p aria-live="polite" className="font-semibold">{t(STATE_KEY[v.state] ?? 'tapToSpeak')}</p>
            <Button variant="ghost" size="icon" aria-label={t('cancel')} onClick={onClose}><X /></Button>
          </div>
          {recording && <div className="my-2 flex h-10 items-end gap-0.5" aria-hidden>{v.bars.map((b, i) => <span key={i} className="w-1 rounded bg-primary" style={{ height: `${Math.max(4, b * 100)}%` }} />)}</div>}
          {v.micError && <p role="alert" className="text-sm text-red-700">{t(v.micError)}</p>}
          {v.turn?.transcript && <p className="mt-2 text-sm"><span className="text-muted-foreground">{t('transcript')}: </span>{v.turn.transcript}</p>}
          {v.turn?.assistantText && <p className={`mt-2 text-lg ${v.turn.queued ? 'text-amber-800' : ''}`}>{text(v.turn.assistantText)}</p>}
          {v.turn?.turnId === 'restored' && <p className="text-xs text-muted-foreground">{t('resumeConversation')}</p>}
          {v.turn?.error && <p role="alert" className="mt-1 text-sm text-red-700">{v.turn.error}</p>}
          {v.turn && !v.turn.audioUrl && v.turn.assistantText && !v.turn.queued && v.turn.state !== 'error' && !SENTINELS[v.turn.assistantText] && <p className="text-xs text-muted-foreground">{t('browserVoice')}</p>}
          {v.turn?.understanding === 'rules' && v.turn.understandingNote && <p className="text-xs text-muted-foreground">Basic rules · {v.turn.understandingNote === 'not_configured' ? 'Groq key/model not set' : v.turn.understandingNote}</p>}
          {v.slowProcessing && <p className="text-sm">{t('slowProcessing')}</p>}
          <form className="mt-3 flex gap-2" onSubmit={e => { e.preventDefault(); if (!typed.trim() || v.busy || recording) return; player.current.stop(); void v.submitText(typed.trim()); setTyped(''); }}>
            <Input aria-label="Type a business command" placeholder="Type a command instead" value={typed} onChange={e=>setTyped(e.target.value)} disabled={v.busy || recording}/><Button type="submit" disabled={!typed.trim() || v.busy || recording}>Send</Button>
          </form>
          <div className="mt-3 flex flex-wrap gap-2">
            {v.turn?.requiresConfirmation && (<>
              <Button className="min-h-[48px] flex-1" disabled={v.busy} onClick={() => v.submitControl('confirm')}>{t('confirm')}</Button>
              <Button variant="outline" className="min-h-[48px] flex-1" disabled={v.busy} onClick={() => v.submitControl('cancel')}>{t('cancel')}</Button>
            </>)}
            {v.turn?.assistantText && !v.turn.queued && !SENTINELS[v.turn.assistantText] && <Button variant="outline" aria-label={t('replay')} className="min-h-[48px]" onClick={replay}><Volume2 /></Button>}
          </div>
        </section>
      )}
      {!v.open && <Button variant="outline" className="fixed bottom-24 right-24 z-40" onClick={() => v.openVoice('text')}>Type command</Button>}
      <Button onClick={onMic} disabled={v.busy} aria-label={recording ? t('done') : t('tapToSpeak')}
        className="fixed bottom-24 right-4 z-50 h-16 w-16 rounded-full shadow-lg">
        {recording ? <Square className="h-7 w-7" /> : <Mic className="h-7 w-7" />}
      </Button>
    </>
  );
}
