import type {
  CustomerDetail,
  CustomerSummary,
  DashboardData,
  Readiness,
  SummaryReport,
  Transaction,
  VoiceResponse,
} from '@/types';
import type { ApiClient, ApiResult, VoiceControl, VoiceTurnInput } from '@/services/api';

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<ApiResult<T>> {
  try {
    const res = await fetch(`${BASE_URL}${path}`, init);
    if (!res.ok) {
      if (res.status === 404) return { ok: false, error: `${path} not found`, kind: 'not_found' };
      if (res.status === 400 || res.status === 422) return { ok: false, error: await res.text(), kind: 'bad_request' };
      return { ok: false, error: `${path} failed with ${res.status}`, kind: 'server' };
    }
    return { ok: true, value: (await res.json()) as T };
  } catch (err) {
    return {
      ok: false,
      error: err instanceof Error ? err.message : 'network error',
      kind: 'network',
    };
  }
}

function extFor(mime: string): string {
  if (mime.includes('mp4')) return 'm4a';
  if (mime.includes('ogg')) return 'ogg';
  if (mime.includes('wav')) return 'wav';
  if (mime.includes('webm')) return 'webm';
  return 'bin';
}

/** Real HTTP client matching API_CONTRACT.md. */
export class HttpApiClient implements ApiClient {
  readonly previewMode = false;

  getHealth() {
    return request<{ status: string }>('/health');
  }

  getDashboard() {
    return request<DashboardData>('/dashboard');
  }

  getTransactions() {
    return request<Transaction[]>('/transactions');
  }

  async getCustomers(): Promise<ApiResult<CustomerSummary[]>> {
    const res = await request<{ customers: CustomerSummary[] } | CustomerSummary[]>('/customers');
    if (!res.ok) return res;
    const value = Array.isArray(res.value) ? res.value : res.value.customers;
    return { ok: true, value };
  }

  getCustomer(customerId: string) {
    return request<CustomerDetail>(`/customers/${encodeURIComponent(customerId)}`);
  }

  getReportsSummary() {
    return request<SummaryReport>('/reports/summary');
  }

  async startVoiceSession() {
    return request<{ session_id: string }>('/voice/sessions', { method: 'POST' });
  }

  async sendVoiceTurn(input: VoiceTurnInput): Promise<ApiResult<VoiceResponse>> {
    const form = new FormData();
    form.set('request_id', input.requestId);
    form.set('language', input.language);
    if (input.audio) form.set('audio', input.audio, `turn-${input.requestId}.${extFor(input.audio.type)}`);
    if (input.textHint) form.set('text_hint', input.textHint);
    if (input.control) form.set('control', input.control);
    return request<VoiceResponse>(`/voice/sessions/${encodeURIComponent(input.sessionId)}/turn`, {
      method: 'POST',
      body: form,
    });
  }

  synthesizeSpeech(text: string, language: string) {
    return request<{ audio_url: string }>('/speech/synthesize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language }),
    });
  }

  reverseTransaction(transactionId: string) {
    return request<{ reversed: boolean }>(`/transactions/${encodeURIComponent(transactionId)}/reverse`, { method: 'POST' });
  }

  getReadiness() {
    return request<Readiness>('/ready');
  }
}

export type { VoiceControl };
