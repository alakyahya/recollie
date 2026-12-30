// Single requests to the local service: writes, and reads that belong to one action. Screens read through the store.
import { say } from './lang.js';
const token = () => document.querySelector('meta[name="recollie-token"]')?.content || '';
let onMoved = () => {};
/** The store wants to know which data a write moved. */
export const whenMoved = (listener) => { onMoved = listener; };

export class ApiError extends Error {
  constructor(message, status, payload) {
    super(message);
    this.status = status;
    this.payload = payload;
  }
}

export function messageFrom(payload, status) {
  const detail = payload?.detail ?? payload?.error ?? payload;
  if (typeof detail === 'string') return detail;
  if (detail?.error) return detail.error;
  if (Array.isArray(detail)) return detail.map((d) => d.msg || String(d)).join(' · ');
  if (status === 404) return say('This record was not found.');
  if (status === 409) return say('This record was changed somewhere else. Open its current form and try again.');
  if (status >= 500) return say('The local service could not finish the request. Look into the service log.');
  return say('The request failed ({status}).', { status });
}

export async function api(address, { method = 'GET', body, timeout = 20000, headers: more } = {}) {
  const headers = { Accept: 'application/json', ...more };
  if (body !== undefined && !(body instanceof Blob)) headers['Content-Type'] = 'application/json';
  if (method !== 'GET') headers['X-Recollie-Token'] = token();
  try {
    const response = await fetch(address, { method, headers, body: body === undefined || body instanceof Blob ? body : JSON.stringify(body), signal: AbortSignal.timeout(timeout) });
    const moved = response.headers.get('X-Recollie-Moved');
    if (moved) onMoved(Object.fromEntries(moved.split(' ').map((part) => { const [name, count] = part.split('='); return [name, Number(count)]; })));
    const type = response.headers.get('content-type') || '';
    const payload = type.includes('application/json') ? await response.json() : await response.text();
    if (!response.ok) throw new ApiError(messageFrom(payload, response.status), response.status, payload);
    return payload;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error?.name === 'TimeoutError') throw new ApiError(say('The local service did not answer in time. It may still be reading; try again in a moment.'), 0);
    throw new ApiError(say('The local service cannot be reached. Start it with start.bat.'), 0);
  }
}

export const post = (address, body, options) => api(address, { ...options, method: 'POST', body: body ?? {} });
export const patch = (address, body, options) => api(address, { ...options, method: 'PATCH', body });
export const del = (address, options) => api(address, { ...options, method: 'DELETE' });
/** A file as it is; it may be large. */
export const sendFile = (address, file, headers) => api(address, { method: 'POST', body: file, headers, timeout: 1800000 });
