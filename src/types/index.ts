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
  items?: { name: string; quantity: number; unit: string; lineTotal: number | null }[];
  createdAt: string;
}

export interface CustomerSummary {
  id: string;
  name: string;
  totalPurchases: number;
  visitCount: number;
  outstandingBalance: number;
  phone?: string | null;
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
  lowStock?: LowStockItem[];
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
  | 'inventory'
  | 'reminder'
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

export interface LowStockItem { id: number; name: string; unit: string; level: number; threshold: number }
export interface AuthSession { token: string; expiresIn: number; business: { id: number; name: string; language: LanguageCode } }
export type ProductUnit = 'kg' | 'l' | 'piece' | 'packet';
export interface Product { id: number; name: string; unit: ProductUnit; level: number; lowStockThreshold: number | null; isLow: boolean; sellingPrice: number | null; purchasePrice: number | null }
export interface StockMovement { id: number; kind: string; quantity: number; totalCost: number | null; note: string | null; voided: boolean; created_at: string }
export interface Reminder {
  id: number; customerId: string; amountDue: number; language: string; text: string;
  status: 'prepared' | 'share_initiated'; channel: string | null; createdAt: string; statusNote: string;
}
export interface VoiceSessionState {
  session_id: string; state: VoiceTurnState; language: string; assistant_text: string | null;
  requires_confirmation: boolean; transaction_preview: TransactionPreview | null; expired: boolean;
}
export interface OnboardingPrompt { assistant_text: string; audio_url: string | null; tts_error: string | null }
export interface OnboardingListen {
  error: string | null; transcript: string | null; language?: LanguageCode | null; business_name?: string | null; assistant_text: string;
}
