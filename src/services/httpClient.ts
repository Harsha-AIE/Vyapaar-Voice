import type {
  AuthSession,
  CustomerDetail,
  CustomerSummary,
  DashboardData,
  LanguageCode,
  OnboardingListen,
  OnboardingPrompt,
  Product,
  ProductUnit,
  Readiness,
  Reminder,
  StockMovement,
  SummaryReport,
  Transaction,
  VoiceResponse,
  VoiceSessionState,
} from '@/types';
import type { ApiClient, ApiResult, ErrorKind, VoiceControl, VoiceTurnInput } from '@/services/api';
import { AUTH_EXPIRED_EVENT, getToken } from '@/services/auth';

const BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

/** FastAPI errors are `{detail: string | [{msg}] | {message}}`; show the server's own words. */
async function errorText(res: Response, fallback: string): Promise<string> {
  try {
    const j = (await res.json()) as { detail?: unknown };
    const d = j.detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) return d.map((x) => (x as { msg?: string }).msg ?? '').filter(Boolean).join('; ') || fallback;
    if (d && typeof d === 'object' && 'message' in d) return String((d as { message: unknown }).message);
  } catch { /* not JSON */ }
  return fallback;
}

function authHeaders(extra?: HeadersInit): Headers {
  const h = new Headers(extra);
  const t = getToken();
  if (t) h.set('Authorization', `Bearer ${t}`);
  return h;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<ApiResult<T>> {
  try {
    const res = await fetch(`${BASE_URL}${path}`, { ...init, headers: authHeaders(init.headers) });
    if (!res.ok) {
      const kind: ErrorKind = ({ 400: 'bad_request', 422: 'bad_request', 401: 'unauthorized', 404: 'not_found', 409: 'conflict', 429: 'rate_limited' } as Record<number, ErrorKind>)[res.status] ?? 'server';
      if (kind === 'unauthorized' && getToken()) window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
      return { ok: false, error: await errorText(res, `${path} failed with ${res.status}`), kind };
    }
    return { ok: true, value: (await res.json()) as T };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : 'network error', kind: 'network' };
  }
}

const json = (method: string, body: unknown): RequestInit => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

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

  startVoiceSession(language?: LanguageCode) {
    return request<{ session_id: string }>(`/voice/sessions${language ? `?language=${language}` : ''}`, { method: 'POST' });
  }

  getVoiceSession(sessionId: string) {
    return request<VoiceSessionState>(`/voice/sessions/${encodeURIComponent(sessionId)}`);
  }

  cancelVoiceSession(sessionId: string) {
    return request<{ cancelled: boolean }>(`/voice/sessions/${encodeURIComponent(sessionId)}/cancel`, { method: 'POST' });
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

  async fetchAudio(url: string): Promise<ApiResult<Blob>> {
    try {
      const abs = url.startsWith('/') && /^https?:/.test(BASE_URL) ? new URL(url, BASE_URL).toString() : url;
      const res = await fetch(abs, { headers: authHeaders() });
      if (!res.ok) return { ok: false, error: 'audio unavailable', kind: res.status === 404 ? 'not_found' : 'server' };
      return { ok: true, value: await res.blob() };
    } catch (err) {
      return { ok: false, error: err instanceof Error ? err.message : 'network error', kind: 'network' };
    }
  }

  register(b: { phone: string; pin: string; businessName: string; language: LanguageCode }) {
    return request<AuthSession>('/auth/register', json('POST', { phone: b.phone, pin: b.pin, business_name: b.businessName, language: b.language }));
  }

  login(b: { phone: string; pin: string }) {
    return request<AuthSession>('/auth/login', json('POST', b));
  }

  getProfile() {
    return request<{ id: number; name: string; language: LanguageCode; phoneLast4: string }>('/business/profile');
  }

  patchProfile(b: { name?: string; preferredLanguage?: LanguageCode }) {
    return request<{ id: number; name: string; language: LanguageCode }>('/business/profile', json('PATCH', { name: b.name, preferred_language: b.preferredLanguage }));
  }

  patchCustomer(customerId: string, body: { phone?: string | null; name?: string }) {
    return request<CustomerSummary>(`/customers/${encodeURIComponent(customerId)}`, json('PATCH', body));
  }

  getReminders(customerId?: string) {
    return request<Reminder[]>(`/reminders${customerId ? `?customer_id=${encodeURIComponent(customerId)}` : ''}`);
  }

  prepareReminder(customerId: string, language?: LanguageCode) {
    return request<Reminder>('/reminders', json('POST', { customer_id: Number(customerId), language }));
  }

  markShareInitiated(reminderId: number, channel: 'whatsapp' | 'sms' | 'copy') {
    return request<Reminder>(`/reminders/${reminderId}/share-initiated`, json('POST', { channel }));
  }

  getProducts() {
    return request<Product[]>('/products');
  }

  createProduct(b: { name: string; unit: ProductUnit; openingQuantity?: number; lowStockThreshold?: number; sellingPrice?: number; requestId: string }) {
    return request<Product>('/products', json('POST', { name: b.name, unit: b.unit, opening_quantity: b.openingQuantity, low_stock_threshold: b.lowStockThreshold, selling_price: b.sellingPrice, request_id: b.requestId }));
  }

  addStockMovement(b: { productId: number; kind: 'purchase' | 'adjustment'; quantity: number; cost?: number; note?: string; requestId: string }) {
    return request<{ id: number; product: Product }>('/inventory/movements', json('POST', { product_id: b.productId, kind: b.kind, quantity: b.quantity, cost: b.cost, note: b.note, request_id: b.requestId }));
  }

  updateProductPrice(productId: number, sellingPrice: number | null) {
    return request<Product>(`/products/${productId}`, json('PATCH', { selling_price: sellingPrice }));
  }

  getStockMovements(productId: number) {
    return request<StockMovement[]>(`/products/${productId}/movements`);
  }

  onboardingPrompt(step: 'language' | 'name' | 'name_confirm' | 'welcome', language: LanguageCode, name?: string) {
    return request<OnboardingPrompt>('/onboarding/prompt', json('POST', { step, language, name }));
  }

  onboardingListen(step: 'language' | 'name', language: LanguageCode, audio: Blob) {
    const form = new FormData();
    form.set('step', step); form.set('language', language);
    form.set('audio', audio, `onboarding.${extFor(audio.type)}`);
    return request<OnboardingListen>('/onboarding/listen', { method: 'POST', body: form });
  }
}

export type { VoiceControl };
