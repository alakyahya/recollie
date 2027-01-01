// Every date is shown in the person's own time zone and language, whatever form the source has.
import { LOCALE, TIMEZONE as TZ, say } from './lang.js';

const dayFmt = /* @__PURE__ */ new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' });
const timeFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, hour: '2-digit', minute: '2-digit' });
const shortFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, day: 'numeric', month: 'short' });
const longFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, day: 'numeric', month: 'long', year: 'numeric' });
const fullFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const monthFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, month: 'long', year: 'numeric' });
const weekdayFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, weekday: 'long' });
const shortDayFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, weekday: 'short' });
const spanFmt = /* @__PURE__ */ new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, day: 'numeric', month: 'long' });
const number = /* @__PURE__ */ new Intl.NumberFormat(LOCALE);

/** Accepts ISO strings, Unix seconds or milliseconds (as numbers or strings). */
export function toDate(value) {
  if (value === null || value === undefined || value === '') return null;
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? null : value;
  const numeric = typeof value === 'number' ? value : /^\d+(\.\d+)?$/.test(String(value)) ? Number(value) : null;
  const date = numeric !== null ? new Date(numeric > 1e11 ? numeric : numeric * 1000) : new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

export const dayKey = (value = new Date()) => {
  const date = toDate(value);
  return date ? dayFmt.format(date) : '';
};

export function fromDayKey(key) {
  const [y, m, d] = key.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d, 9));
}

export function shiftDay(key, days) {
  const date = fromDayKey(key);
  date.setUTCDate(date.getUTCDate() + days);
  return dayKey(date);
}

/** The seven days of the week around a day, Monday first. */
export function weekOf(key) {
  const monday = shiftDay(key, -((fromDayKey(key).getUTCDay() + 6) % 7));
  return Array.from({ length: 7 }, (_, i) => shiftDay(monday, i));
}

export const time = (value) => (toDate(value) ? timeFmt.format(toDate(value)) : '');
export const shortDate = (value) => (toDate(value) ? shortFmt.format(toDate(value)) : '');
export const longDate = (value) => (toDate(value) ? longFmt.format(toDate(value)) : '');
export const fullDate = (value) => (toDate(value) ? fullFmt.format(toDate(value)) : '');
export const monthYear = (value) => (toDate(value) ? monthFmt.format(toDate(value)) : '');
export const weekday = (value) => (toDate(value) ? weekdayFmt.format(toDate(value)) : '');
/** The day of the week in three or four letters. */
export const shortDay = (key) => shortDayFmt.format(fromDayKey(key));
/** From one day to another, as a person writes it. */
export const fromTo = (first, last) => spanFmt.formatRange(fromDayKey(first), fromDayKey(last));
export const num = (value) => number.format(value ?? 0);

export function relative(value) {
  const date = toDate(value);
  if (!date) return '';
  const seconds = Math.round((Date.now() - date.getTime()) / 1000);
  if (seconds < 45) return say('just now');
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return say('{minutes} min ago', { minutes });
  const hours = Math.round(minutes / 60);
  if (hours < 24) return say('{hours} h ago', { hours });
  const today = dayKey();
  const key = dayKey(date);
  if (key === shiftDay(today, -1)) return say('yesterday {date}', { date: time(date) });
  const days = Math.round(hours / 24);
  if (days < 7) return say('{days} day[s] ago', { days });
  return date.getFullYear() === new Date().getFullYear() ? shortDate(date) : longDate(date);
}

const oneDigit = /* @__PURE__ */ new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 });
export function bytes(value) {
  if (value === null || value === undefined) return '—';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let size = value;
  let unit = 0;
  while (size >= 1000 && unit < units.length - 1) {
    size /= 1000;
    unit += 1;
  }
  return `${size >= 100 || unit === 0 ? Math.round(size) : oneDigit.format(size)} ${units[unit]}`;
}

export function greeting(date = new Date()) {
  const hour = Number(new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, hour: 'numeric', hourCycle: 'h23' }).format(date));
  if (hour < 5) return say('Good night');
  if (hour < 12) return say('Good morning');
  if (hour < 18) return say('Good afternoon');
  return say('Good evening');
}


export const percent = (part) => part.toLocaleString(LOCALE, { style: 'percent', maximumFractionDigits: 0 });

export function shortId(id = '') {
  const parts = String(id).split('-');
  return parts.length > 1 ? `${parts.slice(0, -1).join('-')}-${parts.at(-1).slice(0, 6)}` : String(id).slice(0, 10);
}

/** Text copied from a rich editor carries its marks escaped ("\*\*") and a "\" at the end of its lines. */
export const unescaped = (text = '') => String(text).replace(/\\([*#|[\]])/g, '$1').replace(/\\(?=\s*(\n|$))/g, '');

/** Previews never show markup or wrapper tags from transcripts. */
export const plain = (text = '') => unescaped(text).replace(/<[^>]{1,200}>/g, ' ').replace(/!?\[([^\]]*)\]\([^)]*\)?/g, '$1').replace(/\*\*|__|`+|^#{1,6}\s/gm, '').replace(/\s+/g, ' ').trim();

/** A title taken from a message is the first words of the text itself; then the text alone is enough. */
export const titleIsText = (title, text) => Boolean(title && text) && plain(text).startsWith(plain(title).replace(/…$/, '').slice(0, 60));

/** How long ago in as few letters as possible, for a narrow list. */
export function brief(value) {
  const date = toDate(value);
  if (!date) return '';
  const minutes = Math.max(1, Math.round((Date.now() - date.getTime()) / 60000));
  if (minutes < 60) return say('{n} min', { n: minutes });
  if (minutes < 1440) return say('{n} h', { n: Math.round(minutes / 60) });
  if (minutes < 43200) return say('{n} d', { n: Math.round(minutes / 1440) });
  return minutes < 525600 ? say('{n} mo', { n: Math.round(minutes / 43200) }) : say('{n} y', { n: Math.round(minutes / 525600) });
}

/** How long until a moment that has not come yet. */
export function until(value) {
  const date = toDate(value);
  if (!date) return '';
  const minutes = Math.round((date.getTime() - Date.now()) / 60000);
  if (minutes < 1) return say('in a moment');
  if (minutes >= 48 * 60) return say('in {n} day[s]', { n: Math.round(minutes / 1440) });
  return minutes < 60 ? say('in {minutes} min', { minutes }) : say('in {minutes} h', { minutes: Math.round(minutes / 60) });
}
