import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiClient, VoiceControl } from '@/services/api';
import type { LanguageCode, VoiceResponse, VoiceSessionState, VoiceTurnState } from '@/types';
import { useMicRecorder } from './useMicRecorder';
import { nextRequestId, useVoicePartner } from './useVoicePartner';

export type VoiceOpenCause = 'mic' | string; // example-card id or 'summary' etc.

export interface VoiceSessionController {
  // conversation state (subset relevant to rendering)
  state: VoiceTurnState;
  micStatus: ReturnType<typeof useMicRecorder>['status'];
  micError: string | null;
  level: number;
  bars: number[];
  turn: ReturnType<typeof useVoicePartner>['turn'];
  busy: boolean;
  open: boolean;
  openCause: VoiceOpenCause | null;
  openVoice: (cause?: VoiceOpenCause) => void;
  closeVoice: () => void;
  startListening: () => Promise<void>;
  stopAndSubmit: (textHint?: string) => Promise<void>;
  submitControl: (control: VoiceControl) => Promise<void>;
  submitText: (text: string) => Promise<void>;
  restart: () => Promise<void>;
  slowProcessing: boolean;
  acceptResponse: (r: VoiceResponse) => void;
  restore: (sessionId: string, s: VoiceSessionState) => void;
  getSessionId: () => string | null;
}

/**
 * Orchestrates one voice conversation: open, permission, record, submit,
 * confirm/correct/cancel, retry. Keeps mic + API state machine in sync.
 */
export function useVoiceSession(api: ApiClient, language: LanguageCode): VoiceSessionController {
  const mic = useMicRecorder();
  const partner = useVoicePartner({ api, language: () => language });
  const [open, setOpen] = useState(false);
  const [openCause, setOpenCause] = useState<VoiceOpenCause | null>(null);
  const [slowProcessing, setSlowProcessing] = useState(false);
  const slowTimer = useRef<number | null>(null);

  const clearSlowTimer = useCallback(() => {
    if (slowTimer.current !== null) {
      window.clearTimeout(slowTimer.current);
      slowTimer.current = null;
    }
  }, []);

  const armSlowTimer = useCallback(() => {
    clearSlowTimer();
    slowTimer.current = window.setTimeout(() => setSlowProcessing(true), 6000);
  }, [clearSlowTimer]);

  const openVoice = useCallback(
    (cause: VoiceOpenCause = 'mic') => {
      setOpenCause(cause);
      setOpen(true);
      setSlowProcessing(false);
      partner.reset();
    },
    [partner],
  );

  const closeVoice = useCallback(() => {
    mic.cancelRecording();
    clearSlowTimer();
    setSlowProcessing(false);
    setOpen(false);
    partner.reset();
  }, [clearSlowTimer, mic, partner]);

  const startListening = useCallback(async () => {
    setSlowProcessing(false);
    partner.setLocalState('requesting_permission');
    const ok = await mic.ensurePermission();
    if (!ok) {
      partner.setLocalState('error');
      return;
    }
    partner.setLocalState('recording');
    await mic.startRecording();
  }, [mic, partner]);

  const stopAndSubmit = useCallback(
    async (textHint?: string) => {
      clearSlowTimer();
      const blob = await mic.stopRecording();
      if (mic.error) {
        // silent or interrupted recording — surface via error state
        partner.setLocalState('error');
        return;
      }
      if (!blob) {
        partner.setLocalState('error');
        return;
      }
      armSlowTimer();
      await partner.submitTurn({ audio: blob, requestId: nextRequestId(), textHint });
      clearSlowTimer();
      setSlowProcessing(false);
    },
    [armSlowTimer, clearSlowTimer, mic, partner],
  );

  const submitControl = useCallback(
    async (control: VoiceControl) => {
      armSlowTimer();
      await partner.submitControl(control);
      clearSlowTimer();
      setSlowProcessing(false);
    },
    [armSlowTimer, clearSlowTimer, partner],
  );

  const restart = useCallback(async () => {
    mic.cancelRecording();
    partner.reset();
    setSlowProcessing(false);
    await startListening();
  }, [mic, partner, startListening]);

  // While overlay is closed, keep conversation state cleared.
  useEffect(() => {
    if (!open) partner.reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  return {
    state: open ? partner.localState : 'idle',
    micStatus: mic.status,
    micError: mic.error,
    level: mic.level,
    bars: mic.bars,
    turn: partner.turn,
    busy: partner.busy,
    open,
    openCause,
    openVoice,
    closeVoice,
    startListening,
    stopAndSubmit,
    submitControl,
    submitText: async (text) => { armSlowTimer(); try { await partner.submitTurn({ audio: null, requestId: nextRequestId(), textHint: text }); } finally { clearSlowTimer(); setSlowProcessing(false); } },
    restart,
    slowProcessing,
    acceptResponse: partner.acceptResponse,
    restore: partner.restore,
    getSessionId: partner.getSessionId,
  };
}
