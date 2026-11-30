import type { ApiClient } from '@/services/api';

/** Plays backend speech. The file is fetched with the auth header (audio elements cannot send one) and played from a blob URL. */
export class Player {
  private el: HTMLAudioElement | null = null;
  private url: string | null = null;
  private token = 0;

  async play(api: Pick<ApiClient, 'fetchAudio'>, audioUrl: string, onEnd?: () => void): Promise<boolean> {
    this.stop();
    const mine = ++this.token;
    const r = await api.fetchAudio(audioUrl);
    if (!r.ok || mine !== this.token) return false;          // superseded or unavailable
    this.url = URL.createObjectURL(r.value);
    const el = new Audio(this.url); this.el = el;
    el.onended = () => { this.cleanup(); onEnd?.(); };
    try { await el.play(); return true; } catch { this.cleanup(); return false; }   // autoplay can be blocked until a tap
  }

  stop(): void { this.token++; this.el?.pause(); this.cleanup(); if (typeof window !== 'undefined') window.speechSynthesis?.cancel(); }

  private cleanup() { if (this.url) URL.revokeObjectURL(this.url); this.url = null; this.el = null; }
}
