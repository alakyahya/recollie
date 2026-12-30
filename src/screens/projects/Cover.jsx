import React, { useMemo } from 'react';
import { useMotion } from '../../shell/prefs.js';

// A poster for every project, made of its name and of what it is about. Nobody has to draw it: the same project always gets the same one.
const PALETTES = [ // ground, large shape, small shape, letters
  ['#1f4fd8', '#ff7a45', '#ffd24a', '#ffffff'], ['#ff5a3c', '#2b1238', '#ffc2a8', '#fff6ec'], ['#f6c945', '#e0442c', '#1d2b53', '#1a1405'],
  ['#0f6b52', '#f3b63f', '#9fe3b4', '#fdf8e8'], ['#4a2a8c', '#ff86b0', '#ffd76b', '#ffffff'], ['#f2e6d0', '#e2553a', '#1c6e8c', '#231710'],
  ['#101820', '#f2aa4c', '#4bb3a8', '#fff4e2'], ['#ff9dbb', '#c3213f', '#ffe48a', '#3a0717'], ['#0e7c9c', '#ffe066', '#083d56', '#ffffff'],
  ['#c9e265', '#2f5d1e', '#ff8a4c', '#142406'], ['#7a1f2b', '#f4a261', '#e9d8a6', '#fff3e6'], ['#b8d8f0', '#22409a', '#ff6b4a', '#0c1a45'],
];

const MOTIFS = {
  food: (a, b) => <><path d="M130 176a78 78 0 0 1 156 0Z" fill={a} /><circle cx="208" cy="90" r="10" fill={b} /><rect x="112" y="180" width="192" height="12" rx="6" fill={b} /><path d="M160 164a50 50 0 0 1 30-38" stroke={b} strokeWidth="7" fill="none" strokeLinecap="round" /></>,
  game: (a, b) => <><path d="M176 74h46v44h44v46h-44v44h-46v-44h-44v-46h44Z" fill={a} /><circle cx="292" cy="78" r="21" fill={b} /><circle cx="254" cy="44" r="21" fill={b} /></>,
  video: (a, b) => <><path d="M150 46 300 128 150 210Z" fill={a} />{[0, 1, 2, 3, 4, 5, 6].map((i) => <rect key={i} x={286} y={6 + i * 29} width="20" height="16" fill={b} />)}</>,
  web: (a, b) => <><rect x="136" y="66" width="210" height="160" rx="10" fill={a} /><path d="M136 94h210" stroke={b} strokeWidth="6" />{[152, 170, 188].map((x) => <circle key={x} cx={x} cy="80" r="5" fill={b} />)}<path d="m214 118 58 26-25 9-10 26Z" fill={b} /></>,
  book: (a, b) => <>{[[176, 60, a], [212, 38, b], [240, 74, a], [282, 50, b]].map(([x, y, c], i) => <rect key={x} x={x} y={y} width={[32, 24, 38, 26][i]} height="190" fill={c} />)}<rect x="181" y="80" width="22" height="6" fill={b} /><rect x="246" y="96" width="26" height="6" fill={b} /></>,
  money: (a, b) => <>{[0, 1, 2, 3].map((i) => <rect key={i} x={168 + i * 38} y={150 - i * 28} width="30" height={64 + i * 28} fill={a} />)}<circle cx="196" cy="66" r="30" fill={b} /><circle cx="196" cy="66" r="19" fill="none" stroke={a} strokeWidth="5" /></>,
  memory: (a, b) => <><circle cx="236" cy="112" r="84" fill={a} /><path d="M236 60v104M191 86l90 52M281 86l-90 52" stroke={b} strokeWidth="6" />{[[236, 60], [236, 164], [191, 86], [281, 138], [281, 86], [191, 138], [236, 112]].map(([x, y]) => <circle key={x + '-' + y} cx={x} cy={y} r="11" fill={b} />)}</>,
  music: (a, b) => <><circle cx="238" cy="118" r="88" fill={a} /><circle cx="238" cy="118" r="60" fill="none" stroke={b} strokeWidth="3" /><circle cx="238" cy="118" r="44" fill="none" stroke={b} strokeWidth="3" /><circle cx="238" cy="118" r="25" fill={b} /></>,
  home: (a, b) => <><path d="M134 210V126l52-44 52 44v84Z" fill={a} /><path d="M214 210V92l48-42 60 42v118Z" fill={b} /><rect x="172" y="146" width="26" height="30" fill={b} /><rect x="256" y="112" width="26" height="30" fill={a} /></>,
  world: (a, b) => <><circle cx="242" cy="82" r="58" fill={a} /><ellipse cx="242" cy="82" rx="98" ry="20" fill="none" stroke={b} strokeWidth="8" transform="rotate(-18 242 82)" /><path d="m96 210 62-66 40 38 44-50 92 78Z" fill={b} /></>,
  tools: (a, b) => <><path d="M150 210 252 108a44 44 0 0 1 56-56l-28 28 8 24 24 8 28-28a44 44 0 0 1-56 56L186 242Z" fill={a} /><path d="M296 150c18 24 26 36 26 48a26 26 0 0 1-52 0c0-12 8-24 26-48Z" fill={b} /></>,
  design: (a, b) => <><circle cx="206" cy="92" r="56" fill={a} /><rect x="230" y="96" width="92" height="92" fill={b} /><path d="m150 204 42-74 42 74Z" fill={b} /></>,
  shop: (a, b) => <><path d="M164 92h136l14 130H150Z" fill={a} /><path d="M200 110V80a32 32 0 0 1 64 0v30" fill="none" stroke={b} strokeWidth="9" strokeLinecap="round" /></>,
  arcs: (a, b) => <>{[106, 82, 58, 34].map((r, i) => <circle key={r} cx="240" cy="112" r={r} fill={i % 2 ? b : a} />)}</>,
  tiles: (a, b) => <>{[0, 1, 2].flatMap((x) => [0, 1, 2, 3].map((y) => <path key={`${x}${y}`} d="M0 0h50a50 50 0 0 1-50 50Z" fill={(x + y) % 2 ? a : b} transform={`translate(${170 + x * 50} ${y * 50}) rotate(${((x * 2 + y) % 4) * 90} 25 25)`} />))}</>,
  stripes: (a, b) => <>{[0, 1, 2, 3, 4].map((i) => <path key={i} d={`M${150 + i * 44} 210 ${250 + i * 44} -10h22L${172 + i * 44} 210Z`} fill={i % 2 ? b : a} />)}</>,
  sun: (a, b) => <>{Array.from({ length: 12 }, (_, i) => <rect key={i} x="232" y="8" width="16" height="44" fill={b} transform={`rotate(${i * 30} 240 118)`} />)}<circle cx="240" cy="118" r="56" fill={a} /></>,
};
const ABSTRACT = ['arcs', 'tiles', 'stripes', 'sun'];
// What a project is about, by the first of these words in its name or its purpose. Any other language gets one of the plain patterns.
const SUBJECTS = [
  ['food', /\b(cook|dinner|food|recipe|restaurant|kitchen|yemek|tarif|mutfak|restoran|lokanta)/], ['game', /\b(game|unity|unreal|godot|gameplay|oyun)/],
  ['video', /\b(video|youtube|film|movie|reels|clip|klip|sinema|kanal)/], ['music', /\b(music|song|audio|sound|podcast|müzik|şarkı|ses)\b/],
  ['book', /\b(book|novel|read|story|kitap|roman|okuma|hikâye|hikaye)/], ['money', /\b(money|budget|finance|expense|invoice|trading|para|bütçe|gelir|gider|finans|fatura)\b/],
  ['home', /\b(real estate|property|apartment|house|emlak|konut|daire|rezidans)/], ['shop', /\b(shop|store|e-?commerce|product|mağaza|satış|ürün|alışveriş)/],
  ['memory', /\b(memory|knowledge|brain|agent|assistant|hafıza|bilgi|ajan|asistan|yapay zek)/], ['world', /\b(world|planet|map|space|travel|dünya|gezegen|harita|uzay|gezi|seyahat)/],
  ['tools', /\b(repair|service|clean|plumb|tamir|onarım|tesisat|ilaçlama|temizlik)/], ['design', /\b(design|logo|brand|art|portfolio|tasarım|marka|sanat|portf[oö]lyo|kapak)\b/],
  ['web', /\b(website|web|site|landing|browser|sitesi|tarayıcı|sayfa)/],
];

const LEADING = ['game', 'video']; // a game about a house is a game
const seedOf = (text) => [...text].reduce((h, c) => Math.imul(h ^ c.codePointAt(0), 16777619) >>> 0, 2166136261);

function subject(name, about, seed) {
  for (const text of [name, about]) {
    const plain = ` ${(text || '').toLocaleLowerCase()}`;
    // \b knows no Turkish letters, so a word begins after a space or a mark instead.
    const found = SUBJECTS.map(([key, words]) => [plain.search(new RegExp(words.source.replace(/^\\b/, '(?<![\\p{L}\\d])').replace(/\\b$/, '(?![\\p{L}\\d])'), 'u')), key]).filter(([where]) => where >= 0).sort((a, b) => LEADING.includes(b[1]) - LEADING.includes(a[1]) || a[0] - b[0]);
    if (found.length) return found[0][1];
  }
  return ABSTRACT[seed % ABSTRACT.length];
}

/** The picture of a cover: a GIF stands still for somebody who asked for less motion. */
export const pictureOf = (cover, moving) => (!moving && cover.still) || cover.url;

/** Ground, large shape, small shape and letters: a project has the same colours everywhere. */
export const coloursOf = (title) => PALETTES[(seedOf(title) >>> 4) % PALETTES.length];

/** The cover of a project. All of them have one form: the picture above on the right, the words below on the left, always in the same size. */
export function Cover({ project, cover }) {
  const { title, purpose } = project;
  const motif = useMemo(() => subject(title, purpose, seedOf(title)), [title, purpose]);
  const [ground, a, b, ink] = coloursOf(title);
  const moving = useMotion();
  const words = cover?.words || title;
  return (
    <span className={`poster ${cover?.url ? 'pictured' : ''}`} style={{ '--ground': ground, '--letters': ink }} aria-hidden="true">
      {cover?.url ? <img src={pictureOf(cover, moving)} alt="" loading="lazy" /> : (
        <svg viewBox="0 0 320 200"><g transform="translate(112 3) scale(.58)">{MOTIFS[motif](a, b)}</g></svg>
      )}
      {(!cover?.url || cover.named) && <span className="cover-words"><span>{words}</span></span>}
    </span>
  );
}
