// The sky's map (site/README.md, "The sky"): where each star goes, with nothing of the page, so that the tests run it.
// A constellation for each category. Its most popular homebrews stand on a figure that says the need; the others are
// around it, the more popular the nearer. The same homebrews on the same screen always give the same sky.

// Each figure in a square from -1 to 1: its places, the most popular homebrew on the first, and the lines from one to the next.
export const FIGURES = {
  controllers: { at: [[-0.9, 0.55], [0.9, 0.55], [-0.6, -0.4], [0.6, -0.4], [-0.3, 0.2], [0.3, 0.2], [0, -0.4]], lines: [[0, 2, 6, 3, 1, 5, 4, 0]] },
  emulators: { at: [[-0.55, -0.9], [0.55, -0.9], [0.55, 0.9], [-0.55, 0.9], [-0.25, -0.05], [0.25, -0.05], [0, 0.45]], lines: [[0, 1, 2, 3, 0], [4, 5], [6]] },
  files: { at: [[-0.9, 0.65], [0.9, 0.65], [0.9, -0.35], [-0.9, -0.65], [-0.25, -0.65], [0, -0.35]], lines: [[3, 0, 1, 2, 5, 4, 3], [5, 3]] },
  games: { at: [[0, -0.95], [0.28, -0.3], [0.95, -0.22], [0.42, 0.2], [0.6, 0.88], [0, 0.48], [-0.6, 0.88], [-0.42, 0.2], [-0.95, -0.22], [-0.28, -0.3]], lines: [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0]] },
  launchers: { at: [[0, -0.95], [0.38, -0.3], [0.38, 0.4], [0.75, 0.85], [0, 0.55], [-0.75, 0.85], [-0.38, 0.4], [-0.38, -0.3]], lines: [[0, 1, 2, 3, 4, 5, 6, 7, 0]] },
  media: { at: [[-0.55, 0.7], [0.5, 0.45], [-0.25, -0.65], [0.8, -0.9], [-0.25, 0.6], [0.8, 0.35], [0.28, -0.78]], lines: [[0, 4, 2, 6, 3, 5, 1]] },
  mods: { at: [[-0.85, 0.85], [-0.1, 0.1], [0.2, -0.75], [0.75, -0.2], [0.35, -0.3], [0.85, -0.75], [-0.5, 0.5]], lines: [[0, 6, 1, 4, 2], [4, 3], [4, 5]] },
  network: { at: [[0, 0.8], [-0.35, 0.3], [0.35, 0.3], [-0.65, -0.15], [0.65, -0.15], [-0.95, -0.6], [0.95, -0.6], [0, 0.1], [0, -0.45], [0, -0.95]], lines: [[1, 7, 2], [3, 8, 4], [5, 9, 6], [0]] },
  overlays: { at: [[-0.9, -0.6], [0.3, -0.6], [0.3, 0.2], [-0.9, 0.2], [0.9, -0.15], [0.9, 0.7], [-0.3, 0.7]], lines: [[0, 1, 2, 3, 0], [1, 4, 5, 6, 3]] },
  saves: { at: [[0, 0.35], [0, -0.9], [-0.45, -0.1], [0.45, -0.1], [-0.85, 0.3], [-0.85, 0.85], [0.85, 0.85], [0.85, 0.3]], lines: [[1, 0], [2, 0, 3], [4, 5, 6, 7]] },
  stores: { at: [[-0.75, -0.25], [0.75, -0.25], [0.85, 0.85], [-0.85, 0.85], [-0.35, -0.25], [0, -0.85], [0.35, -0.25]], lines: [[0, 4, 6, 1, 2, 3, 0], [4, 5, 6]] },
  streaming: { at: [[-0.9, -0.7], [0.9, -0.7], [0.9, 0.35], [-0.9, 0.35], [0, 0.35], [-0.4, 0.85], [0.4, 0.85]], lines: [[0, 1, 2, 4, 3, 0], [5, 4, 6]] },
  system: { at: [[0, -0.9], [0.8, -0.45], [0.8, 0.45], [0, 0.9], [-0.8, 0.45], [-0.8, -0.45], [0, 0]], lines: [[0, 1, 2, 3, 4, 5, 0], [6]] },
  themes: { at: [[0.85, -0.85], [0.1, 0], [-0.2, 0.2], [-0.75, 0.35], [-0.85, 0.9], [-0.3, 0.75], [0.05, 0.4]], lines: [[0, 1, 2, 3, 4, 5, 6, 1]] },
};
const TURN = Math.PI * (3 - Math.sqrt(5));

const seed = (text) => {
  let at = 2166136261;
  for (let i = 0; i < text.length; i += 1) at = Math.imul(at ^ text.charCodeAt(i), 16777619);
  return ((at ^ (at >>> 15)) >>> 0) / 4294967296;
};

// A rectangle shared between weights, each part as near a square as can be: [{x, y, w, h}] in the order given, the heaviest first.
export const share = (weights, box) => {
  const parts = [], total = weights.reduce((sum, one) => sum + one, 0);
  let { x, y, w, h } = box, at = 0;
  const scale = (w * h) / total;
  while (at < weights.length) {
    const side = Math.min(w, h);
    let best = Infinity, sum = 0, end = at;
    while (end < weights.length) {
      const next = sum + weights[end] * scale;
      const worst = Math.max(...weights.slice(at, end + 1).map((one) => { const long = (one * scale) / (next / side), wide = next / side; return Math.max(long / wide, wide / long); }));
      if (worst > best) break;
      best = worst; sum = next; end += 1;
    }
    const thick = sum / side;
    let along = 0;
    for (const one of weights.slice(at, end)) {
      const long = (one * scale) / thick;
      parts.push(w >= h ? { x, y: y + along, w: thick, h: long } : { x: x + along, y, w: long, h: thick });
      along += long;
    }
    if (w >= h) { x += thick; w -= thick; } else { y += thick; h -= thick; }
    at = end;
  }
  return parts;
};

// How bright a homebrew is, from 0 to 1, by its popularity: a scale of magnitudes, as for the stars.
export const magnitude = (points) => Math.min(1, Math.log10(points + 1) / 4.4);

// The sky of a device ("" is all of them): its constellations, and for each star of `apps` its place, or null when it is not there.
export const map = (apps, console, width, height) => {
  const inside = new Map();
  apps.forEach((app, at) => {
    if (console && !(console in app.consoles)) return;
    if (!inside.has(app.category)) inside.set(app.category, []);
    inside.get(app.category).push(at);
  });
  const places = new Array(apps.length).fill(null);
  // By number, softened: a need with three homebrews has its room too.
  const kinds = [...inside].sort((a, b) => b[1].length - a[1].length || (a[0] < b[0] ? -1 : 1));
  const heavy = kinds.map(([, those]) => (those.length + 4) ** 0.42);
  const least = Math.max(...heavy) * 0.42;
  const parts = kinds.length ? share(heavy.map((one) => Math.max(one, least)), { x: 0, y: 0, w: width, h: height }) : [];
  const groups = kinds.map(([key, those], number) => {
    const { x, y, w, h } = parts[number];
    // The name goes under it.
    const middle = { x: x + w / 2, y: y + (h - 22) / 2 }, wide = w * 0.46, high = Math.max(20, (h - 30) * 0.47);
    const figure = FIGURES[key] ?? FIGURES.system, size = Math.min(wide, high) * 0.74, lean = (seed(key) - 0.5) * 0.36;
    const point = ([px, py]) => [middle.x + (px * Math.cos(lean) - py * Math.sin(lean)) * size, middle.y + (px * Math.sin(lean) + py * Math.cos(lean)) * size];
    those.sort((a, b) => apps[b].points - apps[a].points || apps[b].downloads - apps[a].downloads || (apps[a].id < apps[b].id ? -1 : 1));
    const main = Math.min(those.length, figure.at.length), rest = those.length - main;
    const spacing = Math.sqrt((Math.PI * wide * high) / Math.max(those.length, 1));
    those.forEach((at, rank) => {
      if (rank < main) { const [px, py] = point(figure.at[rank]); places[at] = { x: px, y: py, group: number, rank, main: true }; return; }
      const off = seed(apps[at].id), off2 = seed(`${apps[at].id}.`);
      // Closer in the middle, thinner outside, and no clean edge: a cloud, not a disc.
      const angle = (rank - main) * TURN + number, far = ((rank - main + 0.6) / (rest + 0.4)) ** 0.56 * (0.9 + 0.1 * Math.sin(angle * 3 + number * 2) + (off - 0.5) * 0.24);
      places[at] = { x: middle.x + Math.cos(angle) * far * wide + (off2 - 0.5) * spacing, y: middle.y + Math.sin(angle) * far * high + (off - 0.5) * spacing, group: number, rank, main: false };
    });
    const lines = figure.lines.flatMap((line) => line.slice(1).map((to, i) => [line[i], to])).filter(([a, b]) => a < main && b < main).map(([a, b]) => [those[a], those[b]]);
    return { key, x: middle.x, y: middle.y, w, h, foot: y + h - 20, stars: those, lines, spacing };
  });
  return { groups, places };
};

// The star under a finger: the nearest one within reach, a bright one a little further. `see` says where one is on the screen, or null.
export const nearest = (count, see, x, y, reach) => {
  let found = -1, best = Infinity;
  for (let at = 0; at < count; at += 1) {
    const one = see(at);
    if (!one) continue;
    const far = Math.hypot(one.x - x, one.y - y) - one.r;
    if (far < reach && far < best) { best = far; found = at; }
  }
  return found;
};

// The names that would cover one another, moved up or down: two buttons on top of each other leave too little of each to
// touch. `boxes`: {x, y, w, h} about their middles, between the heights 0 and `height`. Gives each one's height.
export const apart = (boxes, height) => {
  const placed = [], found = boxes.map(({ y }) => y);
  const order = boxes.map((_, at) => at).sort((a, b) => boxes[a].y - boxes[b].y || a - b);
  for (const at of order) {
    const { x, y, w, h } = boxes[at];
    const beside = placed.filter((one) => Math.abs(one.x - x) < (one.w + w) / 2);
    const free = (top) => beside.every((one) => Math.abs(one.y - top) >= (one.h + h) / 2);
    // Where it is, or just above or below one it would cover: the nearest that is free and on the screen.
    const could = [y, ...beside.flatMap((one) => [one.y - (one.h + h) / 2, one.y + (one.h + h) / 2])]
      .filter((top) => free(top) && (top === y || (top >= h / 2 && top <= height - h / 2)))
      .sort((a, b) => Math.abs(a - y) - Math.abs(b - y));
    found[at] = could[0] ?? y;
    placed.push({ x, y: found[at], w, h });
  }
  return found;
};
