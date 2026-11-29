import type { LanguageCode, TransactionType, PaymentStatus } from '@/types';

const LOCALE_BY_LANGUAGE: Record<LanguageCode, string> = {
  te: 'te-IN',
  hi: 'hi-IN',
  en: 'en-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
};

export function localeFor(lang: LanguageCode): string {
  return LOCALE_BY_LANGUAGE[lang];
}

export function formatMoney(amount: number): string {
  return `₹${amount.toLocaleString('en-IN')}`;
}

export function formatMoneyLabeled(amount: number, lang: LanguageCode): string {
  return `₹${amount.toLocaleString('en-IN')} ${rupeesWord(lang)}`;
}

function rupeesWord(lang: LanguageCode): string {
  switch (lang) {
    case 'te':
      return 'రూపాయలు';
    case 'hi':
      return 'रुपये';
    case 'ta':
      return 'ரூபாய்';
    case 'kn':
      return 'ರೂಪಾಯಿಗಳು';
    default:
      return 'rupees';
  }
}

export function formatDateIndian(iso: string, lang: LanguageCode): string {
  return new Date(iso).toLocaleDateString(localeFor(lang), {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });
}

export function formatTimeShort(iso: string, lang: LanguageCode): string {
  return new Date(iso).toLocaleTimeString(localeFor(lang), {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  });
}

export function formatDayShort(dayLabel: string): string {
  return dayLabel;
}

export function transactionTypeKey(type: TransactionType): string {
  switch (type) {
    case 'sale':
      return 'sale';
    case 'expense':
      return 'expense';
    case 'customer_payment':
      return 'payment';
  }
}

export function paymentStatusKey(status: PaymentStatus): string {
  switch (status) {
    case 'paid':
      return 'paid';
    case 'partial':
      return 'partial';
    case 'credit':
      return 'credit';
  }
}
