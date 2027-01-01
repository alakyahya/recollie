// The Recollie dog in the four forms a person can choose from. The logo, the icon of the browser tab and the first icon of the page
// (scripts/build.mjs) are all drawn from here.
export const BRAND = '#12b76a';
const INK = '#10201a';
const EARS = '<path d="M35 20C54 27 80 43 92 58L48 106C35 80 29 48 35 20Z"/><path d="M108 58L133 37L171 73L152 106Z"/>';
const HEAD = '<path d="M100 44C137 44 161 62 163 92C164 107 173 116 170 127C159 127 153 133 147 143C135 167 120 187 100 187S65 167 53 143C47 133 41 127 30 127C27 116 36 107 37 92C39 62 63 44 100 44Z"/>';
const FACE = 'M92 60C93 50 107 50 108 60L113 87C117 102 141 113 139 138C137 160 119 179 100 179S63 160 61 138C59 113 83 102 87 87Z';
const FLAP = 'M133 37L171 73L137 80Z';
const NOSE = 'M82 127C82 118 118 118 118 127C118 138 107 146 100 146S82 138 82 127Z';
const EYES = (r, fill) => `<circle cx="66" cy="98" r="${r}" fill="${fill}"/><circle cx="134" cy="98" r="${r}" fill="${fill}"/>`;

/** The light edge the dark dog wears on a dark ground. */
export const edge = `<g class="dog-edge" fill="#f4fff8" stroke="#f4fff8" stroke-width="12" stroke-linejoin="round">${EARS}${HEAD}</g>`;
const colours = '<g fill="#10201a" stroke="#10201a" stroke-width="4" stroke-linejoin="round"><path d="M35 20C54 27 80 43 92 58L48 106C35 80 29 48 35 20Z"/><path d="M108 58L133 37L171 73L152 106Z"/></g><path fill="#ffb05c" d="M46 42C58 48 68 55 75 62L54 84C48 70 45 56 46 42Z"/><path fill="#10201a" d="M100 44C137 44 161 62 163 92C164 107 173 116 170 127C159 127 153 133 147 143C135 167 120 187 100 187S65 167 53 143C47 133 41 127 30 127C27 116 36 107 37 92C39 62 63 44 100 44Z"/><path fill="#fff" d="M92 60C93 50 107 50 108 60L113 87C117 102 141 113 139 138C137 160 119 179 100 179S63 160 61 138C59 113 83 102 87 87Z"/><path fill="#ffb05c" stroke="#ffb05c" stroke-width="4" stroke-linejoin="round" d="M133 37L171 73L137 80Z"/><ellipse cx="68" cy="75" rx="8.500" ry="6" transform="rotate(-18 68 75)" fill="#ffb05c"/><ellipse cx="126" cy="76" rx="7" ry="5" transform="rotate(18 126 76)" fill="#ffb05c"/><ellipse cx="68" cy="97" rx="11.500" ry="12.500" fill="#fff"/><circle cx="70" cy="98" r="8.500" fill="#10201a"/><circle cx="73" cy="94.500" r="2.800" fill="#fff"/><ellipse cx="132" cy="97" rx="11.500" ry="12.500" fill="#fff"/><circle cx="130" cy="98" r="8.500" fill="#10201a"/><circle cx="133" cy="94.500" r="2.800" fill="#fff"/><path fill="#ff7f7f" d="M91 160H109V168A9 9 0 0 1 91 168Z"/><path fill="#10201a" d="M82 127C82 118 118 118 118 127C118 138 107 146 100 146S82 138 82 127Z"/><ellipse cx="93" cy="127" rx="5" ry="2.600" fill="#fff" opacity=".35"/><path fill="none" stroke="#10201a" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" d="M100 144V154C98 164 86 164 81 156M100 154C102 164 114 164 119 156"/>';
// A mask is found by its name in the whole page, and the same dog may stand there twice.
const flat = (colour, mask) => `<mask id="${mask}" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><path fill="#fff" d="M0 0H200V200H0Z"/><path d="${FACE}"/><path d="${FLAP}" stroke="#000" stroke-width="12" stroke-linejoin="round"/>${EYES(10, '#000')}</mask>`
  + `<g mask="url(#${mask})" fill="${colour}" stroke="${colour}" stroke-width="4" stroke-linejoin="round">${EARS}${HEAD}</g><path fill="${colour}" d="${FLAP}"/><path fill="${colour}" d="${NOSE}"/>`;
const line = (colour, mask) => `<mask id="${mask}" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><g fill="#fff" stroke="#fff" stroke-width="12" stroke-linejoin="round">${EARS}${HEAD}</g><g>${EARS}${HEAD}</g>`
  + `<path fill="#fff" d="${FACE}"/><path fill="#fff" d="${FLAP}"/>${EYES(10, '#fff')}<path d="${NOSE}"/></mask><path mask="url(#${mask})" fill="${colour}" d="M0 0H200V200H0Z"/>`;

export const DOGS = ['classic', 'minimal', 'line', 'outline'];
/** The dog of the logo: what stands inside an <svg viewBox="10 8 180 188">. */
export function dog(form, mask) {
  if (form === 'minimal') return flat('currentColor', mask);
  if (form === 'line') return line('#fff', mask);
  return (form === 'outline' ? edge.replace(' class="dog-edge"', '') : edge) + colours;
}

const tab = (ground, inside) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><rect width="200" height="200" rx="44" fill="${ground}"/>${inside}</svg>`;
const placed = (inside) => `<g transform="translate(12 10) scale(.88)">${inside}</g>`;
// At the size of a tab the usual dog has no mouth and larger eyes.
const small = `<g transform="translate(2 -2) scale(.98)"><g fill="${INK}" stroke="${INK}" stroke-width="6" stroke-linejoin="round">${EARS}${HEAD}</g><path fill="#fff" transform="translate(16 6) scale(.84 .97)" d="${FACE}"/>`
  + `<path fill="#ffb05c" stroke="#ffb05c" stroke-width="8" stroke-linejoin="round" d="${FLAP}"/><circle cx="61" cy="98" r="9" fill="#fff"/><circle cx="139" cy="98" r="9" fill="#fff"/><ellipse cx="100" cy="142" rx="21" ry="16" fill="${INK}"/></g>`;
const ICONS = {
  classic: () => tab(BRAND, small), minimal: () => tab('#fff', placed(flat(INK, 'm'))), line: () => tab('#0b5a35', placed(line('#fff', 'm'))),
  outline: () => tab(INK, placed(edge + colours)),
};
/** The icon of the browser tab, as an address. */
export const tabIcon = (form) => `data:image/svg+xml,${encodeURIComponent((ICONS[form] || ICONS.classic)())}`;
