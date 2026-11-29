import type {
  CustomerDetail,
  CustomerSummary,
  DashboardData,
  Readiness,
  LanguageCode,
  SummaryReport,
  Transaction,
  VoiceResponse,
} from '@/types';

export type ApiResult<T> = { ok: true; value: T } | { ok: false; error: string; kind: 'network' | 'server' | 'not_found' | 'bad_request' };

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
  startVoiceSession(): Promise<ApiResult<{ session_id: string }>>;
  sendVoiceTurn(input: VoiceTurnInput): Promise<ApiResult<VoiceResponse>>;
  synthesizeSpeech(text: string, language: LanguageCode): Promise<ApiResult<{ audio_url: string }>>;
  /** Local preview convenience: remove a transaction. Returns not_supported on the real backend until specified. */
  /** Reversal keeps an audit trail; the record leaves all totals and balances. */
  reverseTransaction(transactionId: string): Promise<ApiResult<{ reversed: boolean }>>;
  getReadiness(): Promise<ApiResult<Readiness>>;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly kind: 'network' | 'server' | 'not_found' | 'bad_request',
  ) {
    super(message);
  }
}
