import type { LanguageCode } from '@/types';

export const LANGUAGES: Array<{
  code: LanguageCode;
  nativeName: string;
  englishName: string;
  available: boolean;
  speechTag: string;
}> = [
  { code: 'te', nativeName: 'తెలుగు', englishName: 'Telugu', available: true, speechTag: 'te-IN' },
  { code: 'hi', nativeName: 'हिन्दी', englishName: 'Hindi', available: true, speechTag: 'hi-IN' },
  { code: 'en', nativeName: 'English', englishName: 'English', available: true, speechTag: 'en-IN' },
  { code: 'ta', nativeName: 'தமிழ்', englishName: 'Tamil', available: false, speechTag: 'ta-IN' },
  { code: 'kn', nativeName: 'ಕನ್ನಡ', englishName: 'Kannada', available: false, speechTag: 'kn-IN' },
];

export function isLanguageCode(value: string | null): value is LanguageCode {
  return value === 'te' || value === 'hi' || value === 'en' || value === 'ta' || value === 'kn';
}
