import type {
  CustomerDetail,
  CustomerSummary,
  AuthSession,
  DashboardData,
  LanguageCode,
  OnboardingListen,
  OnboardingPrompt,
  Product,
  ProductUnit,
  Readiness,
  Reminder,
  StockMovement,
  VoiceSessionState,
  SummaryReport,
  Transaction,
  VoiceResponse,
} from '@/types';

export type ErrorKind = 'network' | 'server' | 'not_found' | 'bad_request' | 'unauthorized' | 'conflict' | 'rate_limited';
export type ApiResult<T> = { ok: true; value: T } | { ok: false; error: string; kind: ErrorKind };

export type VoiceControl = 'confirm' | 'correct' | 'cancel';

export interface VoiceTurnInput {
  sessionId: string;
  audio: Blob | null;
  language: LanguageCode;
  requestId: string;
  control?: VoiceControl;
  /** Optional hint text (e.g. from an example card tap) used only when audio transcription is unavailable. */
  textHint?: string;
}

/**
 * The single seam between the UI and the backend. The Python backend
 * implements this contract; the preview provider implements it locally
 * with simulated responses. No component talks to the network directly.
 */
export interface ApiClient {
  readonly previewMode: boolean;

  getHealth(): Promise<ApiResult<{ status: string }>>;
  getDashboard(): Promise<ApiResult<DashboardData>>;
  getTransactions(): Promise<ApiResult<Transaction[]>>;
  getCustomers(): Promise<ApiResult<CustomerSummary[]>>;
  getCustomer(customerId: string): Promise<ApiResult<CustomerDetail>>;
  getReportsSummary(): Promise<ApiResult<SummaryReport>>;
  startVoiceSession(language?: LanguageCode): Promise<ApiResult<{ session_id: string }>>;
  getVoiceSession(sessionId: string): Promise<ApiResult<VoiceSessionState>>;
  cancelVoiceSession(sessionId: string): Promise<ApiResult<{ cancelled: boolean }>>;
  sendVoiceTurn(input: VoiceTurnInput): Promise<ApiResult<VoiceResponse>>;
  synthesizeSpeech(text: string, language: LanguageCode): Promise<ApiResult<{ audio_url: string }>>;
  /** Local preview convenience: remove a transaction. Returns not_supported on the real backend until specified. */
  /** Reversal keeps an audit trail; the record leaves all totals and balances. */
  reverseTransaction(transactionId: string): Promise<ApiResult<{ reversed: boolean }>>;
  getReadiness(): Promise<ApiResult<Readiness>>;
  /** Authenticated fetch of generated speech (audio elements cannot send Authorization headers). */
  fetchAudio(url: string): Promise<ApiResult<Blob>>;

  register(body: { phone: string; pin: string; businessName: string; language: LanguageCode }): Promise<ApiResult<AuthSession>>;
  login(body: { phone: string; pin: string }): Promise<ApiResult<AuthSession>>;
  getProfile(): Promise<ApiResult<{ id: number; name: string; language: LanguageCode; phoneLast4: string }>>;
  patchProfile(body: { name?: string; preferredLanguage?: LanguageCode }): Promise<ApiResult<{ id: number; name: string; language: LanguageCode }>>;

  patchCustomer(customerId: string, body: { phone?: string | null; name?: string }): Promise<ApiResult<CustomerSummary>>;
  getReminders(customerId?: string): Promise<ApiResult<Reminder[]>>;
  prepareReminder(customerId: string, language?: LanguageCode): Promise<ApiResult<Reminder>>;
  markShareInitiated(reminderId: number, channel: 'whatsapp' | 'sms' | 'copy'): Promise<ApiResult<Reminder>>;

  getProducts(): Promise<ApiResult<Product[]>>;
  createProduct(body: { name: string; unit: ProductUnit; openingQuantity?: number; lowStockThreshold?: number; sellingPrice?: number; requestId: string }): Promise<ApiResult<Product>>;
  addStockMovement(body: { productId: number; kind: 'purchase' | 'adjustment'; quantity: number; cost?: number; note?: string; requestId: string }): Promise<ApiResult<{ id: number; product: Product }>>;
  updateProductPrice(productId: number, sellingPrice: number | null): Promise<ApiResult<Product>>;
  getStockMovements(productId: number): Promise<ApiResult<StockMovement[]>>;

  onboardingPrompt(step: 'language' | 'name' | 'name_confirm' | 'welcome', language: LanguageCode, name?: string): Promise<ApiResult<OnboardingPrompt>>;
  onboardingListen(step: 'language' | 'name', language: LanguageCode, audio: Blob): Promise<ApiResult<OnboardingListen>>;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly kind: ErrorKind,
  ) {
    super(message);
  }
}
