import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiClient, VoiceControl } from '@/services/api';
import type { LanguageCode, VoiceResponse, TransactionPreview, VoiceIntent, VoiceTurnState } from '@/types';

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
  uiAction?: VoiceResponse['ui_action'];
  speechSource?: 'sarvam' | null;
  understanding?: 'groq' | 'rules' | null;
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
}

let requestCounter = 0;
export function nextRequestId(): string {
  requestCounter += 1;
  return `req-${Date.now()}-${requestCounter}`;
}

/** Runs the multi-turn voice conversation against the API client, keeping session + turn state. */
export function useVoicePartner({ api, language }: UseVoicePartnerOptions): VoicePartnerApi {
  const [turn, setTurn] = useState<VoicePartnerTurn | null>(null);
  const [busy, setBusy] = useState(false);
  const [localState, setLocalState] = useState<VoiceTurnState>('idle');
  const sessionIdRef = useRef<string | null>(null);
  const langRef = useRef<string>(language());
  langRef.current = language();

  const ensureSession = useCallback(async (): Promise<string | null> => {
    if (sessionIdRef.current) return sessionIdRef.current;
    const result = await api.startVoiceSession();
    if (!result.ok) {
      setLocalState('error');
      setTurn({
        turnId: 'local',
        state: 'error',
        transcript: null,
        detectedLanguage: langRef.current,
        intent: null,
        assistantText: 'backendUnavailable',
        requiresConfirmation: false,
        transactionPreview: null,
        committedTransactionId: null,
        error: result.error ?? null,
            audioUrl: null,
      });
      return null;
    }
    sessionIdRef.current = result.value.session_id;
    return result.value.session_id;
  }, [api]);

  const runTurn = useCallback(
    async (build: (sessionId: string) => Promise<ApiResultLike>): Promise<VoicePartnerTurn | null> => {
      setBusy(true);
      try {
        const sessionId = await ensureSession();
        if (!sessionId) return null;
        const result = await build(sessionId);
        if (!result.ok) {
          setLocalState('error');
          const failed: VoicePartnerTurn = {
            turnId: 'local',
            state: 'error',
            transcript: null,
            detectedLanguage: langRef.current,
            intent: null,
            assistantText: 'backendUnavailable',
            requiresConfirmation: false,
            transactionPreview: null,
            committedTransactionId: null,
            error: result.error ?? null,
            audioUrl: null,
          };
          setTurn(failed);
          return failed;
        }
        const mapped = mapResponse(result.value);
        setTurn(mapped);
        setLocalState(mapped.state);
        return mapped;
      } finally {
        setBusy(false);
      }
    },
    [ensureSession],
  );

  const submitTurn = useCallback<VoicePartnerApi['submitTurn']>(
    ({ audio, requestId, textHint }) => {
      setLocalState('processing_audio');
      return runTurn((sessionId) =>
        api.sendVoiceTurn({
          sessionId,
          audio,
          language: langRef.current as LanguageCode,
          requestId,
          textHint,
        }),
      );
    },
    [api, runTurn],
  );

  const submitControl = useCallback<VoicePartnerApi['submitControl']>(
    (control) => {
      const sessionId = sessionIdRef.current;
      if (!sessionId) return Promise.resolve(null);
      setLocalState('processing_audio');
      return runTurn((sid) =>
        api.sendVoiceTurn({
          sessionId: sid,
          audio: null,
          language: langRef.current as LanguageCode,
          requestId: nextRequestId(),
          control,
        }),
      );
    },
    [api, runTurn],
  );

  const reset = useCallback(() => {
    sessionIdRef.current = null;
    setTurn(null);
    setLocalState('idle');
  }, []);

  useEffect(() => () => reset(), [reset]);

  return { turn, busy, localState, setLocalState, submitTurn, submitControl, reset };
}

interface ApiResultLike {
  ok: boolean;
  value?: unknown;
  error?: string;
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
    inputSource: v.input_source ?? null,
    ttsError: v.tts_error ?? null,
  };
}

