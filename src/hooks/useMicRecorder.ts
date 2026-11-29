import { useCallback, useEffect, useRef, useState } from 'react';

export type MicStatus =
  | 'unsupported'
  | 'idle'
  | 'requesting'
  | 'ready'
  | 'recording'
  | 'denied'
  | 'unavailable';

export interface MicRecorderState {
  status: MicStatus;
  /** Live input level 0..1 from the Web Audio analyser; 0 when not capturing. */
  level: number;
  /** Rolling waveform samples (0..1) for display; empty when not capturing. */
  bars: number[];
  error: string | null;
  ensurePermission: () => Promise<boolean>;
  startRecording: () => Promise<void>;
  stopRecording: () => Promise<Blob | null>;
  cancelRecording: () => void;
}

const BAR_COUNT = 32;
const SILENT_RMS_THRESHOLD = 0.015;

function MediaRecorderIsSupported(): boolean {
  return typeof window !== 'undefined'
    && typeof window.MediaRecorder !== 'undefined'
    && !!navigator.mediaDevices?.getUserMedia;
}

/**
 * Real microphone access + MediaRecorder capture + Web Audio level metering.
 * The waveform is driven by actual input volume; `bars` stays empty (level 0)
 * whenever the microphone is not genuinely capturing.
 */
export function useMicRecorder(): MicRecorderState {
  const [status, setStatus] = useState<MicStatus>(() => (MediaRecorderIsSupported() ? 'idle' : 'unsupported'));
  const [level, setLevel] = useState(0);
  const [bars, setBars] = useState<number[]>([]);
  const [error, setError] = useState<string | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const peakRef = useRef(0);
  const stopResolverRef = useRef<((blob: Blob | null) => void) | null>(null);

  const teardownMetering = useCallback(() => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    analyserRef.current = null;
    if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') {
      void audioCtxRef.current.close();
    }
    audioCtxRef.current = null;
    setLevel(0);
    setBars([]);
  }, []);

  const releaseStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  }, []);

  const startMetering = useCallback(
    (stream: MediaStream) => {
      const ctx = new AudioContext();
      audioCtxRef.current = ctx;
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      source.connect(analyser);
      analyserRef.current = analyser;

      const data = new Uint8Array(analyser.frequencyBinCount);
      const smoothed = new Array<number>(BAR_COUNT).fill(0);

      const tick = () => {
        const a = analyserRef.current;
        if (!a) return;
        a.getByteTimeDomainData(data);
        let sum = 0;
        for (let i = 0; i < data.length; i++) {
          const v = (data[i] - 128) / 128;
          sum += v * v;
        }
        const rms = Math.sqrt(sum / data.length);
        const scaled = Math.min(1, rms * 4);
        peakRef.current = Math.max(peakRef.current, rms);
        setLevel(scaled);
        // shift+push gives a scrolling waveform driven by real volume
        smoothed.push(scaled);
        smoothed.shift();
        setBars([...smoothed]);
        rafRef.current = requestAnimationFrame(tick);
      };
      rafRef.current = requestAnimationFrame(tick);
    },
    [],
  );

  const ensurePermission = useCallback(async (): Promise<boolean> => {
    if (!MediaRecorderIsSupported()) {
      setStatus('unsupported');
      setError('browserUnsupported');
      return false;
    }
    if (streamRef.current?.active) return true;
    setStatus('requesting');
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
      });
      streamRef.current = stream;
      setStatus('ready');
      return true;
    } catch (err) {
      if (err instanceof DOMException && (err.name === 'NotAllowedError' || err.name === 'SecurityError')) {
        setStatus('denied');
        setError('micDenied');
      } else if (err instanceof DOMException && err.name === 'NotFoundError') {
        setStatus('unavailable');
        setError('micUnavailable');
      } else {
        setStatus('unavailable');
        setError('micUnavailable');
      }
      return false;
    }
  }, []);

  const startRecording = useCallback(async () => {
    setError(null);
    const permitted = await ensurePermission();
    if (!permitted) return;
    // getUserMedia may have been re-acquired by ensurePermission
    const stream = streamRef.current;
    if (!stream) {
      setStatus('unavailable');
      setError('micUnavailable');
      return;
    }
    chunksRef.current = [];
    peakRef.current = 0;
    try {
      const mime = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'].find((m) => MediaRecorder.isTypeSupported(m));
      const recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      recorderRef.current = recorder;
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        teardownMetering();
        releaseStream();
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'application/octet-stream' });
        const wasInterrupted = recorderRef.current?.state === 'inactive' && stopResolverRef.current === null;
        recorderRef.current = null;
        const resolver = stopResolverRef.current;
        stopResolverRef.current = null;
        if (resolver) {
          if (peakRef.current < SILENT_RMS_THRESHOLD) {
            setStatus('ready');
            setError('silentRecording');
            resolver(null);
          } else {
            setStatus('ready');
            resolver(blob);
          }
        } else if (wasInterrupted) {
          setStatus('ready');
          setError('recordingInterrupted');
        }
      };
      recorder.onerror = () => {
        setError('recordingInterrupted');
        setStatus('ready');
      };
      recorder.start();
      setStatus('recording');
      startMetering(stream);
    } catch {
      setStatus('ready');
      setError('micUnavailable');
    }
  }, [ensurePermission, releaseStream, startMetering, teardownMetering]);

  const stopRecording = useCallback((): Promise<Blob | null> => {
    const recorder = recorderRef.current;
    if (!recorder || recorder.state === 'inactive') {
      return Promise.resolve(null);
    }
    return new Promise((resolve) => {
      stopResolverRef.current = resolve;
      recorder.stop();
    });
  }, []);

  const cancelRecording = useCallback(() => {
    const recorder = recorderRef.current;
    stopResolverRef.current = null;
    if (recorder && recorder.state !== 'inactive') {
      recorder.onstop = () => {
        teardownMetering();
        releaseStream();
        recorderRef.current = null;
        setStatus('ready');
      };
      recorder.stop();
    } else {
      teardownMetering();
      releaseStream();
      setStatus('ready');
    }
  }, [releaseStream, teardownMetering]);

  useEffect(
    () => () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
      try {
        if (recorderRef.current && recorderRef.current.state !== 'inactive') recorderRef.current.stop();
      } catch {
        // recorder already stopped
      }
      streamRef.current?.getTracks().forEach((t) => t.stop());
      if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') void audioCtxRef.current.close();
    },
    [],
  );

  return { status, level, bars, error, ensurePermission, startRecording, stopRecording, cancelRecording };
}
