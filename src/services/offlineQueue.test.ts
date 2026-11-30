import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MAX_TRIES, clearConversation, createMemoryStore, discard, enqueue, flush, loadConversation, saveConversation, type QueueStore } from './offlineQueue';
import type { ApiResult } from './api';
import type { VoiceResponse } from '@/types';

const ok = <T,>(value: T): ApiResult<T> => ({ ok: true, value });
const err = (kind: 'network' | 'server' | 'not_found' | 'unauthorized'): ApiResult<never> => ({ ok: false, error: kind, kind });
const turn = (id: string) => ({ turn_id: id, committed_transaction_id: null } as unknown as VoiceResponse);

function fakeApi(send: () => ApiResult<VoiceResponse>, start: () => ApiResult<{ session_id: string }> = () => ok({ session_id: 's-new' })) {
  const sent: { requestId: string; sessionId: string; control?: string }[] = [];
  return { sent, api: {
    startVoiceSession: vi.fn(async () => start()),
    sendVoiceTurn: vi.fn(async (i: { requestId: string; sessionId: string; control?: string }) => { sent.push({ requestId: i.requestId, sessionId: i.sessionId, control: i.control }); return send(); }),
  } as never };
}
let store: QueueStore;
beforeEach(() => { store = createMemoryStore(); });
const item = (id: string, over = {}) => ({ requestId: id, sessionId: 's1', language: 'en' as const, kind: 'control' as const, control: 'confirm' as const, createdAt: Number(id.replace(/\D/g, '')) || 1, ...over });

describe('offline queue', () => {
  it('sends oldest first, removes only after the server answered, and reports each turn', async () => {
    await enqueue(store, item('r2')); await enqueue(store, item('r1'));
    const { api, sent } = fakeApi(() => ok(turn('t')));
    const got: string[] = [];
    const r = await flush(store, api, (t) => got.push(t.turn_id));
    expect(sent.map((s) => s.requestId)).toEqual(['r1', 'r2']); expect(r).toEqual({ sent: 2, failed: 0, offline: false }); expect(got).toHaveLength(2);
    expect(await store.all()).toEqual([]);
  });

  it('keeps the item (and does not burn a retry) while still offline, and stops at the first failure', async () => {
    await enqueue(store, item('r1')); await enqueue(store, item('r2'));
    const { api, sent } = fakeApi(() => err('network'));
    const r = await flush(store, api, () => undefined);
    expect(r.offline).toBe(true); expect(sent).toHaveLength(1);
    const left = await store.all(); expect(left).toHaveLength(2); expect(left.every((i) => i.status === 'pending' && i.tries === 0)).toBe(true);
  });

  it('retries with the SAME request id so the server can replay instead of re-executing', async () => {
    await enqueue(store, item('r1'));
    const a = fakeApi(() => err('network')); await flush(store, a.api, () => undefined);
    const b = fakeApi(() => ok(turn('t'))); await flush(store, b.api, () => undefined);
    expect(a.sent[0].requestId).toBe('r1'); expect(b.sent[0].requestId).toBe('r1');
  });

  it('creates the session first when it could not be created offline', async () => {
    await enqueue(store, item('r1', { sessionId: null, kind: 'audio', control: undefined, audio: new Blob(['x']) }));
    const { api, sent } = fakeApi(() => ok(turn('t'))); await flush(store, api, () => undefined);
    expect(sent[0].sessionId).toBe('s-new');
  });

  it('stays queued when the session cannot be created because we are offline', async () => {
    await enqueue(store, item('r1', { sessionId: null }));
    const { api } = fakeApi(() => ok(turn('t')), () => err('network'));
    expect((await flush(store, api, () => undefined)).offline).toBe(true); expect(await store.all()).toHaveLength(1);
  });

  it('does not retry auth or expired-session failures automatically', async () => {
    await enqueue(store, item('r1')); const { api } = fakeApi(() => err('unauthorized'));
    expect((await flush(store, api, () => undefined)).failed).toBe(1);
    const again = fakeApi(() => ok(turn('t'))); await flush(store, again.api, () => undefined);
    expect(again.sent).toHaveLength(0); expect((await store.all())[0]).toMatchObject({ status: 'failed', lastError: 'unauthorized' });
  });

  it('retries transient server errors up to the limit, then marks the item failed', async () => {
    await enqueue(store, item('r1')); const { api } = fakeApi(() => err('server'));
    for (let i = 0; i < MAX_TRIES; i++) await flush(store, api, () => undefined);
    const [i] = await store.all(); expect(i.status).toBe('failed'); expect(i.tries).toBe(MAX_TRIES);
  });

  it('discard removes one item or all', async () => {
    await enqueue(store, item('r1')); await enqueue(store, item('r2'));
    await discard(store, 'r1'); expect((await store.all()).map((i) => i.requestId)).toEqual(['r2']);
    await discard(store); expect(await store.all()).toEqual([]);
  });

  it('remembers and forgets the unfinished conversation', async () => {
    expect(await loadConversation(store)).toBeUndefined();
    await saveConversation(store, 's9'); expect((await loadConversation(store))?.sessionId).toBe('s9');
    await clearConversation(store); expect(await loadConversation(store)).toBeUndefined();
  });
});
