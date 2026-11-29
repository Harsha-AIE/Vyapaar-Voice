import { useCallback, useEffect, useState } from 'react';
import type { LanguageCode } from '@/types';

const STORAGE_KEY = 'vyaparvoice.settings';

export interface AppSettings {
  playbackEnabled: boolean;
}

interface StoredSettings extends AppSettings {
  version: 1;
}

function read(): StoredSettings {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<StoredSettings>;
      return { version: 1, playbackEnabled: parsed.playbackEnabled ?? true };
    }
  } catch {
    // ignore malformed storage
  }
  return { version: 1, playbackEnabled: true };
}

/** App-level settings (playback preference). persisted locally. */
export function useSettings() {
  const [settings, setSettings] = useState<StoredSettings>(read);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch {
      // storage unavailable
    }
  }, [settings]);

  const setPlaybackEnabled = useCallback((enabled: boolean) => {
    setSettings((s) => ({ ...s, playbackEnabled: enabled }));
  }, []);

  return { settings, setPlaybackEnabled };
}

/** Speak assistant text with the browser TTS voice for the language, if available. */
export function speak(text: string, language: LanguageCode, speechTag: string): boolean {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return false;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = speechTag;
    const voices = window.speechSynthesis.getVoices();
    const match = voices.find((v) => v.lang.toLowerCase().startsWith(language));
    if (match) utter.voice = match;
    window.speechSynthesis.speak(utter);
    return true;
  } catch {
    return false;
  }
}

export function ttsAvailable(): boolean {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}
