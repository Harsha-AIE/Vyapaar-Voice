import { describe, expect, it } from 'vitest';
import { smsUrl, waNumber, whatsappUrl } from './share';

describe('share links', () => {
  it('adds the Indian country code to bare 10-digit numbers only', () => {
    expect(waNumber('98765 43210')).toBe('919876543210'); expect(waNumber('+91 98765 43210')).toBe('919876543210'); expect(waNumber('')).toBeNull(); expect(waNumber(null)).toBeNull();
  });
  it('builds an encoded WhatsApp link, with or without a number', () => {
    expect(whatsappUrl('9876543210', 'Hi Ramesh & co: ₹300')).toBe('https://wa.me/919876543210?text=Hi%20Ramesh%20%26%20co%3A%20%E2%82%B9300');
    expect(whatsappUrl(null, 'x y')).toBe('https://wa.me/?text=x%20y');
  });
  it('builds an sms link', () => { expect(smsUrl('98765 43210', 'a b')).toBe('sms:9876543210?body=a%20b'); expect(smsUrl(undefined, 'a')).toBe('sms:?body=a'); });
});
