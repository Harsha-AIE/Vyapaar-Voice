export type LanguageCode = 'te' | 'hi' | 'en' | 'ta' | 'kn';

export type TransactionType = 'sale' | 'expense' | 'customer_payment';

export type PaymentStatus = 'paid' | 'partial' | 'credit';

export interface Transaction {
  id: string;
  type: TransactionType;
  amount: number;
  amountReceived?: number;
  customerName?: string;
  note?: string;
  paymentStatus?: PaymentStatus;
  createdAt: string;
}

export interface CustomerSummary {
  id: string;
  name: string;
  totalPurchases: number;
  visitCount: number;
  outstandingBalance: number;
  lastVisit: string;
  isReturning: boolean;
}

export interface CustomerTransaction {
  id: string;
  type: TransactionType;
  amount: number;
  amountReceived?: number;
  paymentStatus?: PaymentStatus;
  note?: string;
  createdAt: string;
}

export interface CustomerDetail extends CustomerSummary {
  transactions: CustomerTransaction[];
}

export interface WeeklyPoint {
  day: string;
  sales: number;
  expenses: number;
}

export interface DashboardData {
  todaySales: number;
  todayMoneyReceived: number;
  todayExpenses: number;
  recordedCashSurplus: number;
  outstandingCredit: number;
  returningCustomers: number;
  transactions: Transaction[];
  customers: CustomerSummary[];
  weekly: WeeklyPoint[];
}

export interface SummaryReport {
  totalSales: number;
  totalReceived: number;
  totalExpenses: number;
  outstandingCredit: number;
  recordedCashSurplus: number;
  uniqueCustomers: number;
  returningCustomers: number;
  weekly: WeeklyPoint[];
}

/* Voice session contract (API_CONTRACT.md) */

export type VoiceTurnState =
  | 'idle'
  | 'requesting_permission'
  | 'listening'
  | 'recording'
  | 'processing_audio'
  | 'understanding'
  | 'asking_missing_info'
  | 'awaiting_confirmation'
  | 'speaking'
  | 'success'
  | 'error';

export type VoiceIntent =
  | 'record_sale'
  | 'add_expense'
  | 'record_payment'
  | 'business_summary'
  | 'customer_query'
  | 'unknown';

export interface TransactionPreview {
  type: TransactionType;
  amount?: number;
  amountReceived?: number;
  customerName?: string;
  note?: string;
  missingFields: string[];
}

export interface VoiceResponse {
  session_id: string;
  turn_id: string;
  state: VoiceTurnState;
  transcript: string | null;
  detected_language: LanguageCode;
  intent: VoiceIntent | null;
  assistant_text: string;
  requires_confirmation: boolean;
  transaction_preview: TransactionPreview | null;
  committed_transaction_id: string | null;
  audio_url: string | null;
  error: string | null;
  /** What the backend did with the input; lets the UI label fallbacks honestly. */
  input_source?: 'stt' | 'text_hint' | 'control' | null;
  understanding?: 'groq' | 'rules' | null;
  understanding_note?: string;
  speech_source?: 'sarvam' | null;
  tts_error?: string | null;
  ui_action?: { type: 'navigate'; to: string } | { type: 'language'; code: LanguageCode } | null;
}

export interface ProviderStatus { status: string; detail?: string }
export interface Readiness {
  database: ProviderStatus;
  speech_to_text: ProviderStatus;
  text_to_speech: ProviderStatus;
  llm: ProviderStatus;
}

export interface SystemStatus {
  backendConnected: boolean;
  speechRecognitionReady: boolean;
  speechSynthesisReady: boolean;
  previewMode: boolean;
}
