// The dog of Recollie as SVG: on the pages (shell/Helper.jsx) and in the pictures of the README (demo/cards.html, demo/agents.html).
// What moves by itself on a page carries a class; the stylesheet moves it.
export const INK = '#10201a', GREEN = '#12b76a', DEEP = '#0c8f52', TAN = '#ffb05c', PAPER = '#fff8ec', SKY = '#bfe3ff', NIGHT = '#1b3a4b', CORAL = '#ff7f7f';
export const line = `fill="none" stroke="${INK}" stroke-linecap="round" stroke-linejoin="round"`;
export const wave = (at, every, shift = 0) => Math.sin((at / every + shift) * Math.PI * 2);
export const ease = (q) => q * q * (3 - 2 * q), part = (at, from, to) => ease(Math.min(1, Math.max(0, (at - from) / (to - from))));

/** The head of the logo. open: eyes 0 to 1, or [left, right] to wink; look: where the pupils go; ears: degrees. */
export const head = ({ open = 1, look = [0, 0], ears = 0, tongue = true } = {}) => `
  <g transform="rotate(${ears} 70 80)"><path fill="${INK}" stroke="${INK}" stroke-width="4" stroke-linejoin="round" d="M35 20C54 27 80 43 92 58L48 106C35 80 29 48 35 20Z"/><path fill="${TAN}" d="M46 42C58 48 68 55 75 62L54 84C48 70 45 56 46 42Z"/></g>
  <path fill="${INK}" stroke="${INK}" stroke-width="4" stroke-linejoin="round" d="M108 58L133 37L171 73L152 106Z"/>
  <path fill="${INK}" d="M100 44C137 44 161 62 163 92C164 107 173 116 170 127C159 127 153 133 147 143C135 167 120 187 100 187S65 167 53 143C47 133 41 127 30 127C27 116 36 107 37 92C39 62 63 44 100 44Z"/>
  <path fill="#fff" d="M92 60C93 50 107 50 108 60L113 87C117 102 141 113 139 138C137 160 119 179 100 179S63 160 61 138C59 113 83 102 87 87Z"/>
  <path fill="${TAN}" stroke="${TAN}" stroke-width="4" stroke-linejoin="round" transform="rotate(${-ears} 133 40)" d="M133 37L171 73L137 80Z"/>
  <ellipse cx="68" cy="75" rx="8.5" ry="6" transform="rotate(-18 68 75)" fill="${TAN}"/><ellipse cx="126" cy="76" rx="7" ry="5" transform="rotate(18 126 76)" fill="${TAN}"/>
  ${[68, 132].map((x, i) => [x, Array.isArray(open) ? open[i] : open]).map(([x, open]) => (open < .12 ? `<path ${line} stroke="#fff" style="stroke:#fff" stroke-width="5" d="M${x - 11} 97C${x - 6} 104 ${x + 6} 104 ${x + 11} 97"/>` : `<g class="dog-eye"><g transform="translate(0 ${97 * (1 - open)}) scale(1 ${open})"><ellipse cx="${x}" cy="97" rx="11.5" ry="12.5" fill="#fff"/><g transform="translate(${look[0]} ${look[1]})"><circle cx="${x}" cy="97" r="8.5" fill="${INK}"/><circle cx="${x + 3}" cy="93.500" r="2.8" fill="#fff"/></g></g></g>`)).join('')}
  ${tongue ? `<path fill="${CORAL}" d="M91 160H109V168A9 9 0 0 1 91 168Z"/>` : ''}
  <path fill="${INK}" d="M82 127C82 118 118 118 118 127C118 138 107 146 100 146S82 138 82 127Z"/><ellipse cx="93" cy="127" rx="5" ry="2.6" fill="#fff" opacity=".35"/>
  <path ${line} stroke-width="5" d="M100 144V154C98 164 86 164 81 156M100 154C102 164 114 164 119 156"/>`;

/** The whole dog, sitting, seen from the front; 200 wide, 330 high. wag: degrees of the tail. */
export const sitting = ({ wag = 0, tilt = 0, ...face } = {}) => `
  <g class="dog-tail"><g transform="rotate(${wag} 146 296)"><path fill="${INK}" d="M138 300C176 306 206 280 204 236C203 224 192 224 189 236C184 262 166 274 140 270Z"/><path fill="#fff" d="M204 240C203 224 192 224 189 236C188 242 186 247 183 251C191 254 200 251 204 240Z"/></g></g>
  <path fill="${INK}" d="M62 170C44 214 30 252 32 292C33 312 46 318 62 318H138C154 318 167 312 168 292C170 252 156 214 138 170Z"/>
  <path fill="#fff" d="M70 168C64 200 72 236 100 252C128 236 136 200 130 168Z"/>
  <path fill="${INK}" d="M74 318V262C78 250 90 246 100 252C110 246 122 250 126 262V318Z"/><path ${line} stroke="#33493f" style="stroke:#33493f" stroke-width="3" d="M100 266V312"/>
  <path fill="#fff" d="M64 318C64 300 74 294 82 294S99 300 99 318ZM101 318C101 300 110 294 118 294S136 300 136 318Z"/>
  <path fill="${GREEN}" d="M58 176C80 192 120 192 142 176L146 190C122 208 78 208 54 190Z"/><circle cx="100" cy="206" r="11" fill="${TAN}"/><circle cx="100" cy="206" r="4" fill="${INK}"/>
  <g transform="rotate(${tilt} 100 170)">${head(face)}</g>`;

/** Asleep on its cushion; 460 wide, 250 high. breath: -1 to 1. */
export const lying = ({ breath = 0 } = {}) => `
  <ellipse cx="226" cy="222" rx="222" ry="26" fill="${GREEN}"/><ellipse cx="226" cy="217" rx="198" ry="18" fill="${DEEP}"/>
  <g class="dog-breath"><path fill="${INK}" d="M158 222C156 154 212 ${120 - breath * 5} 300 ${124 - breath * 5}C390 128 440 168 440 206C440 218 432 222 420 222Z"/></g>
  <path fill="${INK}" d="M408 222C444 224 458 204 452 184C449 174 440 176 438 186C436 200 424 204 408 202Z"/>
  <path fill="${INK}" d="M300 222c0-30 30-44 58-38s42 22 42 38z"/><path fill="#fff" d="M284 222c0-15 12-22 28-22s30 7 30 22z"/>
  <g transform="translate(42 ${40 - breath * 2}) rotate(-7 100 120)">${head({ open: 0, tongue: false, ears: -3 })}</g>
  <path fill="#fff" d="M56 224c0-16 14-24 32-24s34 8 34 24zM152 224c0-16 14-24 32-24s34 8 34 24z"/>`;

/** The ball it brings, in the mouth of the head. */
export const ball = `<circle cx="100" cy="160" r="21" fill="${CORAL}" stroke="${INK}" stroke-width="5"/><path ${line} stroke-width="4" d="M83 152C92 160 92 168 86 175M117 152C108 160 108 168 114 175"/>`;
