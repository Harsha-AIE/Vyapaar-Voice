/**
 * Offline outbox for voice turns. Policy:
 *  - Only things the user explicitly did are queued: a finished recording, or a tapped confirm/cancel.
 *  - A queued recording can only produce a *preview that still needs confirmation*; nothing is committed without a confirm.
 *  - Each item keeps its request id, so retries are idempotent on the server (it replays instead of re-executing).
 *  - An item is removed only after the server answered. Until then the UI must show it as pending, never as saved.
 */
import type { ApiClient, VoiceControl } from '@/services/api';
import type { LanguageCode, VoiceResponse } from '@/types';

export const MAX_TRIES = 5;

export interface QueueItem {
  requestId: string;
  sessionId: string | null;      // null when the session itself could not be created offline
  language: LanguageCode;
  kind: 'audio' | 'control';
  control?: VoiceControl;
  audio?: Blob;
  createdAt: number;
  tries: number;
  status: 'pending' | 'failed';
  lastError?: string;
}

export interface QueueStore {
  put(item: QueueItem): Promise<void>;
  all(): Promise<QueueItem[]>;
  remove(requestId: string): Promise<void>;
  getMeta<T>(key: string): Promise<T | undefined>;
  setMeta(key: string, value: unknown): Promise<void>;
  delMeta(key: string): Promise<void>;
}

export function createMemoryStore(): QueueStore {
  const items = new Map<string, QueueItem>(); const meta = new Map<string, unknown>();
  return {
    async put(i) { items.set(i.requestId, { ...i }); },
    async all() { return [...items.values()].map((i) => ({ ...i })).sort((a, b) => a.createdAt - b.createdAt); },
    async remove(id) { items.delete(id); },
    async getMeta<T>(k: string) { return meta.get(k) as T | undefined; },
    async setMeta(k, v) { meta.set(k, v); },
    async delMeta(k) { meta.delete(k); },
  };
}

const DB = 'vyaparvoice-offline';
function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => { r.result.createObjectStore('outbox', { keyPath: 'requestId' }); r.result.createObjectStore('meta'); };
    r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error);
  });
}
function run<T>(store: 'outbox' | 'meta', mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return open().then((db) => new Promise<T>((resolve, reject) => {
    const req = fn(db.transaction(store, mode).objectStore(store));
    req.onsuccess = () => { resolve(req.result); db.close(); }; req.onerror = () => { reject(req.error); db.close(); };
  }));
}

export function createIndexedDbStore(): QueueStore {
  return {
    async put(i) { await run('outbox', 'readwrite', (s) => s.put(i)); },
    async all() { return ((await run('outbox', 'readonly', (s) => s.getAll())) as QueueItem[]).sort((a, b) => a.createdAt - b.createdAt); },
    async remove(id) { await run('outbox', 'readwrite', (s) => s.delete(id)); },
    async getMeta<T>(k: string) { return (await run('meta', 'readonly', (s) => s.get(k))) as T | undefined; },
    async setMeta(k, v) { await run('meta', 'readwrite', (s) => s.put(v, k)); },
    async delMeta(k) { await run('meta', 'readwrite', (s) => s.delete(k)); },
  };
}

/** IndexedDB when available; otherwise in-memory (then pending items do not survive a reload, and the UI says nothing was saved). */
export const defaultStore: QueueStore = typeof indexedDB !== 'undefined' ? createIndexedDbStore() : createMemoryStore();

type Listener = () => void;
const listeners = new Set<Listener>();
export const subscribe = (fn: Listener) => { listeners.add(fn); return () => { listeners.delete(fn); }; };
const notify = () => listeners.forEach((f) => f());

export async function enqueue(store: QueueStore, item: Omit<QueueItem, 'tries' | 'status' | 'createdAt'> & { createdAt?: number }): Promise<void> {
  await store.put({ tries: 0, status: 'pending', createdAt: Date.now(), ...item });
  notify();
}
export async function discard(store: QueueStore, requestId?: string): Promise<void> {
  const all = await store.all();
  for (const i of all) if (!requestId || i.requestId === requestId) await store.remove(i.requestId);
  notify();
}

export interface FlushResult { sent: number; failed: number; offline: boolean }

/** Sends pending items oldest first. Stops at the first network failure (still offline); network failures never use up retries. */
export async function flush(store: QueueStore, api: Pick<ApiClient, 'startVoiceSession' | 'sendVoiceTurn'>, onTurn: (r: VoiceResponse) => void): Promise<FlushResult> {
  const res: FlushResult = { sent: 0, failed: 0, offline: false };
  for (const item of (await store.all()).filter((i) => i.status === 'pending')) {
    let sid = item.sessionId;
    if (!sid) {
      const s = await api.startVoiceSession(item.language);
      if (!s.ok) {
        if (s.kind === 'network') { res.offline = true; break; }
        await store.put({ ...item, status: 'failed', lastError: s.error }); res.failed++; continue;
      }
      sid = s.value.session_id; await store.put({ ...item, sessionId: sid });
    }
    const attempt = item.tries + 1;
    await store.put({ ...item, sessionId: sid, tries: attempt });
    const r = await api.sendVoiceTurn({ sessionId: sid, audio: item.audio ?? null, language: item.language, requestId: item.requestId, control: item.control });
    if (r.ok) { await store.remove(item.requestId); res.sent++; onTurn(r.value); continue; }
    if (r.kind === 'network') { await store.put({ ...item, sessionId: sid, tries: item.tries }); res.offline = true; break; }
    const final = r.kind === 'server' && attempt < MAX_TRIES;      // transient server errors are retried; everything else needs the user
    await store.put({ ...item, sessionId: sid, tries: attempt, status: final ? 'pending' : 'failed', lastError: r.error });
    if (!final) res.failed++;
  }
  notify();
  return res;
}

export interface SavedConversation { sessionId: string; savedAt: number }
const CONV = 'conversation';
export const saveConversation = (s: QueueStore, sessionId: string) => s.setMeta(CONV, { sessionId, savedAt: Date.now() } satisfies SavedConversation);
export const loadConversation = (s: QueueStore) => s.getMeta<SavedConversation>(CONV);
export const clearConversation = (s: QueueStore) => s.delMeta(CONV);
