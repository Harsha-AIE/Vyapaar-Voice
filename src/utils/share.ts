/** Share links for payment reminders. These only OPEN a share sheet; they cannot tell whether a message was sent or delivered. */
export function waNumber(phone: string | null | undefined): string | null {
  const d = (phone ?? '').replace(/\D/g, '');
  if (!d) return null;
  return d.length === 10 ? `91${d}` : d;   // bare 10-digit Indian numbers need the country code for wa.me
}

export function whatsappUrl(phone: string | null | undefined, text: string): string {
  const n = waNumber(phone);
  return `https://wa.me/${n ?? ''}?text=${encodeURIComponent(text)}`;
}

export function smsUrl(phone: string | null | undefined, text: string): string {
  const d = (phone ?? '').replace(/\D/g, '');
  return `sms:${d}?body=${encodeURIComponent(text)}`;
}
