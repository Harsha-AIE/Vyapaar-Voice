import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiClient } from '@/services/api';
import type { VoiceResponse } from '@/types';
import { defaultStore, discard, flush, subscribe, type QueueItem } from '@/services/offlineQueue';

export function useOfflineQueue(api: ApiClient, onTurn: (r: VoiceResponse) => void) {
  const [items, setItems] = useState<QueueItem[]>([]);
  const [flushing, setFlushing] = useState(false);
  const onTurnRef = useRef(onTurn); onTurnRef.current = onTurn;
  const busy = useRef(false);

  const refresh = useCallback(async () => { setItems(await defaultStore.all().catch(() => [])); }, []);
  const retryNow = useCallback(async () => {
    if (busy.current) return;
    busy.current = true; setFlushing(true);
    try { await flush(defaultStore, api, (r) => onTurnRef.current(r)); } finally { busy.current = false; setFlushing(false); await refresh(); }
  }, [api, refresh]);

  useEffect(() => {
    void refresh();
    const unsub = subscribe(() => { void refresh(); });
    const onOnline = () => { void retryNow(); };
    window.addEventListener('online', onOnline);
    void retryNow();                                   // anything left from a previous visit
    return () => { unsub(); window.removeEventListener('online', onOnline); };
  }, [refresh, retryNow]);

  return { items, pending: items.filter((i) => i.status === 'pending').length, failed: items.filter((i) => i.status === 'failed').length, flushing, retryNow, discardAll: () => discard(defaultStore) };
}
