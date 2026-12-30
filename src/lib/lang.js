// The words in the code are English and are their own keys: say('Saved') looks for "Saved" in the language of the person and says it in
// English when it is not there. The server writes the language into the page (backend/lang.py), so nothing waits for it.
const chosen = globalThis.LANGUAGE || {};
export const LOCALE = chosen.locale || 'en-GB';
export const TIMEZONE = chosen.timezone || undefined;

/** say('{n} records', { n }) fills in the places. When something in it is an element, the parts come back as a list React can show. */
export function say(text, values) {
  const said = chosen.words?.[text] || text;
  if (!values) return said;
  const parts = said.split(/\{(\w+)\}/).map((part, i) => (i % 2 ? (part in values ? values[part] : `{${part}}`) : part));
  // "{n} message[s]", "{n} entr[y|ies]": what stands in brackets follows the number before it.
  let one = false;
  for (let i = 0; i < parts.length; i += 1) {
    if (i % 2) one = String(parts[i]?.props?.children ?? parts[i]) === '1';
    else parts[i] = parts[i].replace(/\[(?:([^[\]|]*)\|)?([^[\]|]*)\]/g, (_, single = '', many) => (one ? single : many));
  }
  return parts.some((part) => part !== null && typeof part === 'object') ? parts : parts.map((part) => (part === null || part === undefined || part === false ? '' : part)).join('');
}

/** Lower case as the language writes it: the Turkish I has a dotless small letter. */
export const lower = (text) => String(text).toLocaleLowerCase(LOCALE);
