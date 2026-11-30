/** Token storage. localStorage is used so a reload keeps the session; a production build would prefer HttpOnly cookies. */
const KEY = 'vyaparvoice.token';
export const AUTH_EXPIRED_EVENT = 'vyaparvoice:auth-expired';

export function getToken(): string | null {
  try { return window.localStorage.getItem(KEY); } catch { return null; }
}
export function setToken(token: string): void {
  try { window.localStorage.setItem(KEY, token); } catch { /* storage unavailable */ }
}
export function clearToken(): void {
  try { window.localStorage.removeItem(KEY); } catch { /* storage unavailable */ }
}
