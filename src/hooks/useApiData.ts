import { useCallback, useEffect, useState } from 'react';
import type { ApiResult } from '@/services/api';

/** Loads backend data; exposes a real error instead of falling back to fake values. */
export function useApiData<T>(load: () => Promise<ApiResult<T>>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(load, deps);
  const refresh = useCallback(async () => {
    setLoading(true);
    const r = await run();
    if (r.ok) { setData(r.value); setError(null); } else { setError(r.error); }
    setLoading(false);
  }, [run]);
  useEffect(() => { void refresh(); }, [refresh]);
  return { data, error, loading, refresh };
}
