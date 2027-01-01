// The net of the atlas: who pulls whom, and where everything comes to rest. No page and no drawing in here.
const COOL = 0.018, REST = 0.006, SLOW = 0.62;

/** What the service answered, as points and threads. A project is a point of its own and holds its records. */
export function weave({ nodes, links }, { projects = true, drafts = true, alone = true } = {}, before = new Map()) {
  const points = new Map();
  const shown = nodes.filter((n) => drafts || n.status === 'Geçerli');
  const homes = new Map();
  for (const n of shown) homes.set(n.project, (homes.get(n.project) || 0) + 1);
  const order = [...homes].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const middle = new Map(order.map(([name], i) => [name, { x: Math.cos(i * 2.39996) * 95 * Math.sqrt(i), y: Math.sin(i * 2.39996) * 95 * Math.sqrt(i), i }]));
  const put = (point, x, y) => {
    const old = before.get(point.id);
    points.set(point.id, { ...point, x: old?.x ?? x, y: old?.y ?? y, vx: 0, vy: 0, lit: 1, name: 0, near: new Set(), links: 0, known: Boolean(old) });
  };
  if (projects) for (const [name, count] of order) put({ id: `project ${name}`, project: name, label: name, count, home: true, order: middle.get(name).i }, middle.get(name).x, middle.get(name).y);
  const placed = new Map();
  for (const n of shown) {
    const home = middle.get(n.project);
    const i = placed.get(n.project) || 0;
    placed.set(n.project, i + 1);
    put({ id: n.id, project: n.project, label: n.title, record: n, order: home.i }, home.x + Math.cos(i * 2.39996) * 9 * Math.sqrt(i + 1), home.y + Math.sin(i * 2.39996) * 9 * Math.sqrt(i + 1));
  }
  const threads = [];
  const tie = (a, b, type, why = '') => {
    if (!a || !b) return;
    threads.push({ a, b, type, why });
    a.near.add(b); b.near.add(a);
    if (type !== 'home') { a.links += 1; b.links += 1; }
  };
  for (const l of links) tie(points.get(l.a), points.get(l.b), l.type, l.why);
  if (projects) for (const n of shown) tie(points.get(n.id), points.get(`project ${n.project}`), 'home');
  let list = [...points.values()];
  if (!alone) list = list.filter((p) => p.home || p.links);
  const kept = new Set(list);
  for (const p of list) {
    for (const other of p.near) if (!kept.has(other)) p.near.delete(other);
    p.r = p.home ? 10 + Math.sqrt(p.count) * 2 : 4 + Math.sqrt(p.links) * 1.8;
  }
  // In the order they came into the memory; a project is there with its first record.
  const came = list.filter((p) => p.record).sort((a, b) => String(a.record.createdAt || '').localeCompare(String(b.record.createdAt || '')));
  came.forEach((p, i) => { p.born = i; });
  for (const p of list) if (p.home) p.born = Math.min(...[...p.near].filter((q) => q.record).map((q) => q.born), came.length);
  return { points: list, threads: threads.filter((t) => kept.has(t.a) && kept.has(t.b)), came };
}

/** Lets the net move. heat falls from 1 to 0; below REST nothing stirs any more. */
export class Pull {
  constructor(net, forces) {
    this.net = net;
    this.forces = forces;
    this.heat = 1;
    this.warm = 0; // as long as somebody holds a point, it stays warm
    this.until = Infinity; // only points born before this are there
  }

  get resting() { return this.heat < REST && !this.warm; }

  stir(heat = 0.5) { this.heat = Math.max(this.heat, heat); }

  step() {
    const { push, distance, middle } = this.forces;
    this.heat += (this.warm - this.heat) * COOL;
    const heat = this.heat;
    const points = this.until === Infinity ? this.net.points : this.net.points.filter((p) => p.born < this.until);
    for (const { a, b, type } of this.net.threads) {
      if (a.born >= this.until || b.born >= this.until) continue;
      const long = (type === 'home' ? 46 + Math.sqrt(a.home ? a.count : b.count) * 5 : a.project === b.project ? 44 : type === 'same' ? 120 : 150) * distance;
      const dx = b.x + b.vx - a.x - a.vx || 0.01, dy = b.y + b.vy - a.y - a.vy || 0.01;
      const far = Math.sqrt(dx * dx + dy * dy);
      const hold = type === 'home' ? 0.55 : (a.project === b.project ? 0.3 : 0.05);
      const force = ((far - long) / far) * heat * hold;
      const share = a.near.size / (a.near.size + b.near.size); // who has many threads moves less
      b.vx -= dx * force * share; b.vy -= dy * force * share;
      a.vx += dx * force * (1 - share); a.vy += dy * force * (1 - share);
    }
    for (let i = 0; i < points.length; i += 1) {
      const a = points[i];
      const weight = a.home ? 9 : 1;
      for (let j = i + 1; j < points.length; j += 1) {
        const b = points[j];
        let dx = b.x - a.x, dy = b.y - a.y;
        let square = dx * dx + dy * dy;
        if (square > 360000) continue;
        if (square < 1) { dx = ((i * 7) % 5) - 2.1; dy = ((j * 3) % 5) - 2.2; square = dx * dx + dy * dy; }
        const force = (60 * push * heat) / square;
        const other = b.home ? 9 : 1;
        a.vx -= dx * force * other; a.vy -= dy * force * other;
        b.vx += dx * force * weight; b.vy += dy * force * weight;
        const room = a.r + b.r + (a.home || b.home ? 8 : 4);
        if (square < room * room) { // nobody stands on somebody else
          const apart = ((room / Math.sqrt(square)) - 1) * 0.28;
          a.vx -= dx * apart; a.vy -= dy * apart; b.vx += dx * apart; b.vy += dy * apart;
        }
      }
    }
    for (const p of points) {
      const in_ = 0.025 * heat * (p.home ? 1.6 : 1);
      p.vx -= (p.x * in_) / middle; p.vy -= p.y * in_ * middle; // middle is above 1 where the room is wider than high
      if (p.held) { p.x = p.held.x; p.y = p.held.y; p.vx = 0; p.vy = 0; continue; }
      p.vx *= SLOW; p.vy *= SLOW;
      p.x += p.vx; p.y += p.vy;
    }
  }
}
