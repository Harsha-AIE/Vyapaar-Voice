import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiClient, ApiResult, VoiceControl } from '@/services/api';
import type { LanguageCode, TransactionPreview, VoiceIntent, VoiceResponse, VoiceSessionState, VoiceTurnState } from '@/types';
import { clearConversation, defaultStore, enqueue, saveConversation, type QueueItem } from '@/services/offlineQueue';

interface UseVoicePartnerOptions {
  api: ApiClient;
  language: () => string;
}

export interface VoicePartnerTurn {
  turnId: string;
  state: VoiceTurnState;
  transcript: string | null;
  detectedLanguage: string;
  intent: VoiceIntent | null;
  assistantText: string;
  requiresConfirmation: boolean;
  transactionPreview: TransactionPreview | null;
  committedTransactionId: string | null;
  /** Backend-generated speech for assistantText, or null when synthesis is unavailable. */
  audioUrl: string | null;
  error: string | null;
  /** True when the request is waiting in the offline outbox: it has NOT reached the server and nothing is saved. */
  queued?: boolean;
  uiAction?: VoiceResponse['ui_action'];
  speechSource?: 'sarvam' | null;
  understanding?: 'groq' | 'rules' | null;
  understandingNote?: string;
  inputSource?: 'stt' | 'text_hint' | 'control' | null;
  ttsError?: string | null;
}

export interface VoicePartnerApi {
  turn: VoicePartnerTurn | null;
  /** True while a turn is in flight (audio uploading / backend thinking). */
  busy: boolean;
  /** Reflects the live UI stage, including local phases like permission and recording. */
  localState: VoiceTurnState;
  setLocalState: (s: VoiceTurnState) => void;
  submitTurn: (input: { audio: Blob | null; requestId: string; textHint?: string }) => Promise<VoicePartnerTurn | null>;
  submitControl: (control: VoiceControl) => Promise<VoicePartnerTurn | null>;
  reset: () => void;
  /** Adopt a response that arrived outside the normal flow (offline outbox flush). */
  acceptResponse: (v: VoiceResponse) => void;
  /** Resume an interrupted conversation from the server's description of it. */
  restore: (sessionId: string, s: VoiceSessionState) => void;
  getSessionId: () => string | null;
}

let requestCounter = 0;
export function nextRequestId(): string {
  requestCounter += 1;
  const rand = typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${requestCounter}`;
  return `req-${rand}`;
}

type Draft = Pick<QueueItem, 'requestId' | 'kind' | 'control' | 'audio'>;

function localTurn(lang: string, assistantText: string, extra: Partial<VoicePartnerTurn> = {}): VoicePartnerTurn {
  return { turnId: 'local', state: 'error', transcript: null, detectedLanguage: lang, intent: null, assistantText, requiresConfirmation: false,
    transactionPreview: null, committedTransactionId: null, audioUrl: null, error: null, ...extra };
}

/** Runs the multi-turn voice conversation against the API client, keeping session + turn state. */
export function useVoicePartner({ api, language }: UseVoicePartnerOptions): VoicePartnerApi {
  const [turn, setTurn] = useState<VoicePartnerTurn | null>(null);
  const [busy, setBusy] = useState(false);
  const [localState, setLocalState] = useState<VoiceTurnState>('idle');
  const sessionIdRef = useRef<string | null>(null);
  const langRef = useRef<string>(language());
  langRef.current = language();

  const apply = useCallback((v: VoiceResponse) => {
    const mapped = mapResponse(v);
    sessionIdRef.current = v.session_id;
    setTurn(mapped); setLocalState(mapped.state);
    // Remember an unfinished conversation so a reload can resume it; forget it once it is finished.
    if (mapped.requiresConfirmation || mapped.state === 'asking_missing_info') void saveConversation(defaultStore, v.session_id).catch(() => undefined);
    else void clearConversation(defaultStore).catch(() => undefined);
    return mapped;
  }, []);

  const runTurn = useCallback(
    async (build: (sessionId: string) => Promise<ApiResult<VoiceResponse>>, draft?: Draft): Promise<VoicePartnerTurn | null> => {
      setBusy(true);
      const fail = async (r: Extract<ApiResult<unknown>, { ok: false }>, sessionId: string | null) => {
        if (r.kind === 'network' && draft) {
          await enqueue(defaultStore, { ...draft, sessionId, language: langRef.current as LanguageCode });
          const q = localTurn(langRef.current, 'queuedOffline', { queued: true, state: 'idle' });
          setLocalState('idle'); setTurn(q); return q;
        }
        const t = localTurn(langRef.current, r.kind === 'unauthorized' ? 'sessionExpired' : 'backendUnavailable', { error: r.error });
        setLocalState('error'); setTurn(t); return t;
      };
      try {
        let sid = sessionIdRef.current;
        if (!sid) {
          const s = await api.startVoiceSession(langRef.current as LanguageCode);
          if (!s.ok) return await fail(s, null);
          sid = s.value.session_id; sessionIdRef.current = sid;
        }
        const result = await build(sid);
        if (!result.ok) return await fail(result, sid);
        return apply(result.value);
      } finally {
        setBusy(false);
      }
    },
    [api, apply],
  );

  const submitTurn = useCallback<VoicePartnerApi['submitTurn']>(
    ({ audio, requestId, textHint }) => {
      setLocalState('processing_audio');
      return runTurn(
        (sessionId) => api.sendVoiceTurn({ sessionId, audio, language: langRef.current as LanguageCode, requestId, textHint }),
        audio ? { requestId, kind: 'audio', audio } : undefined,     // dev text hints are never queued
      );
    },
    [api, runTurn],
  );

  const submitControl = useCallback<VoicePartnerApi['submitControl']>(
    (control) => {
      if (!sessionIdRef.current) return Promise.resolve(null);
      setLocalState('processing_audio');
      const requestId = nextRequestId();
      return runTurn(
        (sid) => api.sendVoiceTurn({ sessionId: sid, audio: null, language: langRef.current as LanguageCode, requestId, control }),
        { requestId, kind: 'control', control },
      );
    },
    [api, runTurn],
  );

  const reset = useCallback(() => {
    sessionIdRef.current = null;
    setTurn(null);
    setLocalState('idle');
  }, []);

  const restore = useCallback<VoicePartnerApi['restore']>((sessionId, s) => {
    sessionIdRef.current = sessionId;
    setTurn(localTurn(s.language, s.assistant_text ?? '', { turnId: 'restored', state: s.state, requiresConfirmation: s.requires_confirmation, transactionPreview: s.transaction_preview }));
    setLocalState(s.state);
  }, []);

  useEffect(() => () => reset(), [reset]);

  return { turn, busy, localState, setLocalState, submitTurn, submitControl, reset, acceptResponse: (v) => { apply(v); }, restore, getSessionId: () => sessionIdRef.current };
}

function mapResponse(value: unknown): VoicePartnerTurn {
  const v = value as {
    turn_id: string;
    state: VoiceTurnState;
    transcript: string | null;
    detected_language: string;
    intent: VoiceIntent | null;
    assistant_text: string;
    requires_confirmation: boolean;
    transaction_preview: TransactionPreview | null;
    committed_transaction_id: string | null;
    audio_url: string | null;
    error: string | null;
    ui_action?: VoiceResponse['ui_action'];
    speech_source?: 'sarvam' | null;
    understanding?: 'groq' | 'rules' | null;
    understanding_note?: string;
    input_source?: 'stt' | 'text_hint' | 'control' | null;
    tts_error?: string | null;
  };
  return {
    turnId: v.turn_id,
    state: v.state,
    transcript: v.transcript,
    detectedLanguage: v.detected_language,
    intent: v.intent,
    assistantText: v.assistant_text,
    requiresConfirmation: v.requires_confirmation,
    transactionPreview: v.transaction_preview,
    committedTransactionId: v.committed_transaction_id,
    audioUrl: v.audio_url ?? null,
    error: v.error,
    uiAction: v.ui_action ?? null,
    speechSource: v.speech_source ?? null,
    understanding: v.understanding ?? null,
    understandingNote: v.understanding_note,
    inputSource: v.input_source ?? null,
    ttsError: v.tts_error ?? null,
  };
}

