// The sky (tools/sky_page.py, site/README.md, "The sky"): every homebrew is a star. Drawn on a canvas, only when something
// moves; what it says is in the page: the constellations' names are buttons, and a star's card has its links.
import { apart, magnitude, map, nearest } from "./sky-map.js";

const { root, home, sheets, lang, assets } = document.body.dataset;
const stage = document.querySelector(".sky-stage");
const canvas = stage.querySelector("canvas");
const pen = canvas.getContext("2d");
const names = stage.querySelector(".sky-names");
const panel = stage.querySelector(".sky-panel");
const status = stage.querySelector(".sky-status");
const land = stage.querySelector(".sky-land");
const devices = document.querySelector(".sky-devices");
const words = stage.dataset;
const still = matchMedia("(prefers-reduced-motion: reduce)");
const element = (name, css = "", text = undefined) => Object.assign(document.createElement(name), css ? { className: css } : {}, text === undefined ? {} : { textContent: text });
const drawing = (view, code, css) => {
  const svg = new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}">${code}</svg>`, "image/svg+xml").documentElement;
  svg.setAttribute("class", css);
  svg.setAttribute("aria-hidden", "true");
  return document.importNode(svg, true);
};

// ---- The stars: pale lights, each category its own.
const LIGHTS = { controllers: "#dcc6ff", emulators: "#c5c9ff", files: "#ffe7a6", games: "#ffc2bd", launchers: "#a9e8f5", media: "#ffc3e4", mods: "#bdf0b4", network: "#b5dcff", overlays: "#a5eee2", saves: "#a8f0cd", stores: "#ffd3a1", streaming: "#f3c3ff", system: "#cfe0ff", themes: "#ffc9a8" };
const SPRITE = 64;
const lights = new Map();
const light = (category) => {
  if (!lights.has(category)) {
    const one = document.createElement("canvas"), colour = LIGHTS[category] ?? LIGHTS.system;
    one.width = one.height = SPRITE;
    const ink = one.getContext("2d"), half = SPRITE / 2, halo = ink.createRadialGradient(half, half, 0, half, half, half);
    halo.addColorStop(0, `${colour}90`); halo.addColorStop(0.3, `${colour}38`); halo.addColorStop(1, `${colour}00`);
    ink.fillStyle = halo;
    ink.fillRect(0, 0, SPRITE, SPRITE);
    ink.fillStyle = colour;
    ink.beginPath(); ink.arc(half, half, half / 4, 0, 7); ink.fill();
    ink.fillStyle = "#fff"; ink.beginPath(); ink.arc(half, half, half / 7, 0, 7); ink.fill();
    lights.set(category, one);
  }
  return lights.get(category);
};

let halves = [], talls = [];        // Half the width of each name, and its height.
let apps = [], facts = null, told = null, sky = null;
let width = 0, height = 0, dense = 1;
let console_ = "", chosen = -1, inside = -1, hovered = -1;
// What is looked at: the world's point in the middle of the free part of the stage, and how near.
let eye = { x: 0, y: 0, k: 1 }, trip = null, fade = null, farthest = 20;
const room = { top: 14, bottom: 74 };

// Where the middle of the view is, above the panel when it is at the foot of a phone.
const covered = () => (panel.hidden || width > 600 ? 0 : panel.offsetHeight);
const beside = () => (panel.hidden || width <= 600 ? 0 : panel.offsetLeft + panel.offsetWidth);
const middle = () => ({ x: (width + beside()) / 2, y: (height - covered()) / 2 });
const seen = (x, y) => { const at = middle(); return { x: (x - eye.x) * eye.k + at.x, y: (y - eye.y) * eye.k + at.y }; };
const whole = () => ({ x: middle().x, y: middle().y, k: 1 });
const held = (one) => {
  const k = Math.min(farthest, Math.max(1, one.k)), { x: mx, y: my } = middle(), x = mx / k, y = my / k, free = (width - beside()) / 2 / k;
  const between = (low, value, high) => (low > high ? (low + high) / 2 : Math.min(high, Math.max(low, value)));
  return { k, x: k > 1.05 ? between(free, one.x, width - free) : between(x, one.x, width - free), y: between(y, one.y, height - y + (k > 1.05 ? covered() / k : 0)) };
};

// ---- Drawing: what is in sight, once for each change.
let asked = 0;
const ask = () => { asked ||= requestAnimationFrame(draw); };
const ease = (t) => 1 - (1 - t) ** 3;
const radius = (at) => (0.62 + 2.5 * apps[at].light ** 1.7) * eye.k ** 0.34;

function draw(now) {
  asked = 0;
  let moving = false;
  if (trip) {
    const t = Math.min(1, (now - trip.from) / trip.lasts), e = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2;
    const k = Math.exp(Math.log(trip.a.k) + (Math.log(trip.b.k) - Math.log(trip.a.k)) * e);
    // The point aimed at goes straight to its place while the view comes nearer.
    const part = Math.abs(trip.b.k - trip.a.k) < 0.01 ? e : (1 / trip.a.k - 1 / k) / (1 / trip.a.k - 1 / trip.b.k);
    eye = { k, x: trip.a.x + (trip.b.x - trip.a.x) * part, y: trip.a.y + (trip.b.y - trip.a.y) * part };
    if (t >= 1) { eye = trip.b; trip = null; } else moving = true;
  }
  if (glide) moving = slide(now) || moving;
  const passed = fade ? Math.min(1, (now - fade.from) / fade.lasts) : 1;
  if (fade && passed >= 1) fade = null;
  moving ||= Boolean(fade);

  pen.setTransform(dense, 0, 0, dense, 0, 0);
  pen.clearRect(0, 0, width, height);
  const { groups, places } = sky;
  // The figures.
  pen.lineCap = "round";
  const drawn = fade ? ease(Math.max(0, (passed - 0.45) / 0.55)) : 1;
  groups.forEach((group, at) => {
    pen.strokeStyle = at === inside || at === hovered ? "rgb(207 224 255 / 0.62)" : `rgb(180 203 240 / ${inside < 0 ? 0.5 : 0.26})`;
    pen.lineWidth = Math.min(2, 1.1 * eye.k ** 0.3);
    pen.beginPath();
    for (const [a, b] of group.lines) {
      const from = seen(places[a].x, places[a].y), to = seen(places[b].x, places[b].y);
      const gap = Math.hypot(to.x - from.x, to.y - from.y) || 1, start = Math.min(0.3, (radius(a) + 4) / gap), end = 1 - Math.min(0.3, (radius(b) + 4) / gap);
      const reach = start + (end - start) * drawn;
      if (drawn <= 0) continue;
      pen.moveTo(from.x + (to.x - from.x) * start, from.y + (to.y - from.y) * start);
      pen.lineTo(from.x + (to.x - from.x) * reach, from.y + (to.y - from.y) * reach);
    }
    pen.stroke();
  });
  // The stars. Those that move with a change of device go from their old place to the new one.
  const at0 = middle(), out = 40;
  const labels = [], small = new Map(), shining = [];
  for (let at = 0; at < apps.length; at += 1) {
    const place = places[at], before = fade?.places?.[at];
    if (!place && !before) continue;
    let { x, y } = place ?? before, bright = 1;
    if (fade) {
      const own = ease(Math.min(1, Math.max(0, passed * 1.6 - apps[at].late * 0.6)));
      if (place && before) { x = before.x + (place.x - before.x) * own; y = before.y + (place.y - before.y) * own; } else bright = place ? own : 1 - own;
    }
    const sx = (x - eye.x) * eye.k + at0.x, sy = (y - eye.y) * eye.k + at0.y;
    if (sx < -out || sy < -out || sx > width + out || sy > height + out || bright <= 0.01) continue;
    const r = radius(at), { category, left } = apps[at];
    const alpha = bright * (left ? 0.34 : 0.62 + 0.38 * apps[at].light) * (inside >= 0 && place?.group !== inside ? 0.45 : 1);
    if (!left && r > 1.5) shining.push(at, sx, sy, r * 4, alpha);
    else {
      // The small ones, most of them, are drawn together: a path for each light and strength.
      const key = `${category} ${Math.ceil(alpha * 5)}`;
      let path = small.get(key);
      if (!path) small.set(key, path = new Path2D());
      if (r < 1.2) path.rect(sx - r * 0.89, sy - r * 0.89, r * 1.78, r * 1.78);
      else { path.moveTo(sx + r, sy); path.arc(sx, sy, r, 0, 7); }
    }
    if (place && !fade && (place.group === inside || eye.k > 2.4) && sx > 0 && sx < width && sy > 0 && sy < height) labels.push([place.rank, at, sx, sy, r]);
  }
  for (const [key, path] of small) {
    const [category, strength] = key.split(" ");
    pen.globalAlpha = Number(strength) / 5;
    pen.fillStyle = LIGHTS[category] ?? LIGHTS.system;
    pen.fill(path);
  }
  for (let i = 0; i < shining.length; i += 5) {
    const half = shining[i + 3];
    pen.globalAlpha = shining[i + 4];
    pen.drawImage(light(apps[shining[i]].category), shining[i + 1] - half, shining[i + 2] - half, half * 2, half * 2);
  }
  pen.globalAlpha = 1;
  if (chosen >= 0 && places[chosen]) ring(chosen);
  if (!moving || eye.k > 1.5) write(labels);
  place(at0);
  if (moving) ask();
}

function ring(at) {
  const { x, y } = seen(sky.places[at].x, sky.places[at].y), r = radius(at) + 8;
  pen.strokeStyle = "#ffc983";
  pen.lineWidth = 2;
  pen.beginPath(); pen.arc(x, y, r, 0, 7); pen.stroke();
}

// The names there is room for, the most popular first.
const widths = new Map();
function write(labels) {
  const taken = eye.k > 1.02 ? [[width - 220, 0, width, 64]] : [];       // Not under the buttons.
  pen.font = `500 13px ${getComputedStyle(document.body).fontFamily}`;
  pen.textBaseline = "middle";
  labels.sort((a, b) => (b[1] === chosen) - (a[1] === chosen) || a[0] - b[0]);
  let tries = 0;
  const foot = height - covered();        // Nor under the panel, on a phone.
  for (const [, at, x, y, r] of labels) {
    if (y > foot) continue;
    if ((tries += 1) > 220 || taken.length > 44) break;
    const { name } = apps[at], short = name.length > 24 ? `${name.slice(0, 23)}…` : name;
    if (!widths.has(at)) widths.set(at, pen.measureText(short).width);
    const wide = widths.get(at), right = x + r + 7 + wide < width - 4, from = right ? x + r + 7 : x - r - 7 - wide;
    const box = [from - 4, y - 10, from + wide + 4, y + 10];
    if (from < 2 || taken.some((one) => box[0] < one[2] && box[2] > one[0] && box[1] < one[3] && box[3] > one[1])) continue;
    taken.push(box);
    pen.fillStyle = at === chosen ? "#ffdcae" : apps[at].left ? "rgb(169 184 208 / 0.8)" : "rgb(224 233 248 / 0.92)";
    pen.fillText(short, from, y);
  }
}

// What is in the page over the canvas: the constellations' names and the land.
function place(at) {
  const { groups } = sky;
  const boxes = groups.map((group, number) => {
    const y = (group.foot - eye.y) * eye.k + at.y;
    let x = (group.x - eye.x) * eye.k + at.x;
    if (eye.k <= 1.02) x = Math.max(halves[number], Math.min(width - halves[number], x));
    return { x, y, w: halves[number] * 2, h: talls[number] };
  });
  const tops = eye.k <= 1.02 ? apart(boxes, height - covered()) : boxes.map(({ y }) => y);
  [...names.children].forEach((button, number) => {
    const { x } = boxes[number], y = tops[number];
    button.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
    button.classList.toggle("away", number === inside || x < 0 || x > width || y < (eye.k > 1.02 ? 80 : 0) || y > height - covered());
  });
  land.style.transform = `translateY(${Math.min(110, (eye.k - 1) * 70)}%)`;
  canvas.style.touchAction = eye.k > 1.02 ? "none" : "pan-y";
  stage.classList.toggle("near", eye.k > 1.02);
}

// ---- Going from one place to another.
const go = (to, lasts = 750) => {
  glide = null;
  const b = held(to);
  if (still.matches || !lasts) { eye = b; trip = null; } else trip = { a: { ...eye }, b, from: performance.now(), lasts };
  ask();
};
const towards = (number) => {
  const group = sky.groups[number], free = height - covered();
  go({ x: group.x, y: group.y + 6, k: Math.min(((width - beside()) * 0.94) / group.w, (free * 0.94) / group.h) });
};
const nearTo = (at) => {
  const one = sky.places[at], { spacing } = sky.groups[one.group];
  go({ x: one.x, y: one.y, k: Math.max(eye.k, Math.min(farthest, 40 / spacing)) }, 600);
};

// ---- The panel: a constellation, or one of its stars.
const close = () => {
  const button = element("button", "sky-shut", "×");
  button.type = "button";
  button.setAttribute("aria-label", words.close);
  button.addEventListener("click", back);
  return button;
};
const step = (by, sign, label) => {
  const button = element("button", "sky-step", sign);
  button.type = "button";
  button.dataset.by = by;
  button.setAttribute("aria-label", label);
  button.addEventListener("click", () => walk(by));
  return button;
};
const tile = (app) => {
  if (!app.icon) {
    // The frame the pages draw for it (tile() in site_parts.py).
    const none = Object.assign(element("span", `tile standin c-${app.category}`), { ariaHidden: "true" });
    none.dataset.initial = [...app.name][0].toUpperCase();
    return none;
  }
  return Object.assign(element("img", "tile logo"), { alt: "", width: 56, height: 56, src: assets + (app.icon === 1 ? `pictures/${app.id}/icon.webp` : app.icon) });
};
const listOf = (category) => `${home}apps/${console_ ? `${console_}/` : ""}?category=${category}`;

const open = (number, keyboard = false) => {
  inside = number;
  chosen = -1;
  const group = sky.groups[number], [need, name] = told?.needs[group.key] ?? ["", names.children[number].dataset.name];
  const title = element("h2", "", need || name), first = element("ul", "sky-first"), line = element("p", "sky-count", words.count.replace("{n}", window.once.number(group.stars.length)));
  const to = element("p", "sky-to"), link = element("a", "button", words.list);
  link.href = listOf(group.key);
  for (const at of group.stars.slice(0, 3)) {
    const item = element("li"), button = element("button", "", apps[at].name);
    button.type = "button";
    button.prepend(tile(apps[at]));
    button.addEventListener("click", (event) => choose(at, event.detail === 0));
    item.append(button);
    first.append(item);
  }
  to.append(link);
  const head = element("div", "sky-head");
  head.append(drawing("0 0 56 56", facts.categories[group.key], `tile c-${group.key}`), title, line, close());
  panel.replaceChildren(head, first, to);
  panel.hidden = false;
  say();
  towards(number);
  if (keyboard) first.querySelector("button").focus();
};

function choose(at, keyboard = false) {
  const app = apps[at], one = sky.places[at], again = !panel.hidden && chosen >= 0;
  chosen = at;
  inside = one.group;
  const head = element("div", "sky-head"), title = element("h2"), link = element("a", "", app.name), marks = element("p", "sky-marks");
  link.href = `${sheets}app/${app.id}/`;
  title.append(link);
  title.lang = "en";
  head.append(tile(app), title, element("p", "sky-count", words.by.replace("{author}", () => app.author)), close());
  const about = element("p", "sky-about", told?.apps[at][0] ?? "");
  if (told?.apps[at][2]) about.lang = "en";
  if (told && app.grade !== null) marks.append(element("span", "", told.grades[app.grade]));
  if (app.left) marks.append(element("span", "", words.left));
  marks.append(element("span", "", Object.keys(app.consoles).map((key) => facts.consoles[key]).join(", ")));
  const to = element("p", "sky-to"), sheet = element("a", "button primary", words.sheet);
  sheet.href = link.href;
  // The sheet leads back to this star, in this same sky.
  for (const way of [link, sheet]) way.addEventListener("click", () => { try { sessionStorage.setItem("bivouac-sky", console_); } catch { /* Not kept. */ } });
  to.append(sheet, step(-1, "‹", words.before), step(1, "›", words.next));
  panel.replaceChildren(head, about, marks, to);
  panel.hidden = false;
  const { stars } = sky.groups[inside], rank = stars.indexOf(at);
  to.querySelector("[data-by='-1']").disabled = rank === 0;
  to.querySelector("[data-by='1']").disabled = rank === stars.length - 1;
  say();
  nearTo(at);
  if (!again) window.borealeCount?.("open", "sky");
  if (keyboard) sheet.focus();
}
function walk(by) {
  const { stars } = sky.groups[inside], next = stars[(chosen < 0 ? -1 : stars.indexOf(chosen)) + by];
  if (next === undefined) return;
  const had = panel.contains(document.activeElement);
  choose(next);
  // The same button, to press again.
  if (had) (panel.querySelector(`[data-by="${by}"]:not(:disabled)`) ?? panel.querySelector("a.button")).focus({ preventScroll: true });
}
// From a star to its constellation, then to the whole sky.
function back() {
  const from = inside, had = panel.contains(document.activeElement);
  if (chosen >= 0) { open(inside, had); return; }
  all();
  if (had) names.children[from].focus({ preventScroll: true });
}
function all() {
  inside = chosen = -1;
  panel.hidden = true;
  say();
  go(whole());
}
// The address says the device and the star, to share them.
const say = () => {
  const query = new URLSearchParams({ ...(console_ ? { console: console_ } : {}), ...(inside >= 0 && chosen < 0 ? { category: sky.groups[inside].key } : {}) });
  history.replaceState(history.state, "", `${location.pathname}${query.size ? `?${query}` : ""}${chosen >= 0 ? `#${apps[chosen].id}` : ""}`);
};

// ---- The finger, the mouse, the wheel, the keys.
const pointers = new Map();
let glide = null, pinch = null, pressed = null;
const local = (event) => { const box = canvas.getBoundingClientRect(); return { x: event.clientX - box.left, y: event.clientY - box.top }; };
// Nearer or farther, the point under the fingers staying under them.
const zoom = (at, k, from = eye) => { const m = middle(), wx = from.x + (at.x - m.x) / from.k, wy = from.y + (at.y - m.y) / from.k, near = Math.min(farthest, Math.max(1, k)); return held({ k: near, x: wx - (at.x - m.x) / near, y: wy - (at.y - m.y) / near }); };
function slide(now) {
  const gone = Math.min(40, now - glide.at), slow = 0.995 ** gone;
  glide.at = now;
  eye = held({ ...eye, x: eye.x - (glide.x * gone) / eye.k, y: eye.y - (glide.y * gone) / eye.k });
  glide.x *= slow; glide.y *= slow;
  if (Math.hypot(glide.x, glide.y) < 0.02) glide = null;
  return Boolean(glide);
}
const starAt = (at, reach) => {
  const near = inside >= 0 || eye.k > 1.8;
  return nearest(apps.length, (one) => {
    const place = sky.places[one];
    // From afar, only the figures' own stars: the others are too small to aim at.
    return place && (near || place.main) && (inside < 0 || place.group === inside || eye.k > 3) ? { ...seen(place.x, place.y), r: radius(one) } : null;
  }, at.x, at.y, reach);
};
const groupAt = (at) => sky.groups.findIndex((group) => { const { x, y } = seen(group.x, group.y); return Math.abs(at.x - x) < (group.w * eye.k) / 2 && Math.abs(at.y - y) < (group.h * eye.k) / 2; });

canvas.addEventListener("pointerdown", (event) => {
  if (!sky) return;
  const at = local(event);
  pointers.set(event.pointerId, at);
  if (event.pointerType !== "touch" || eye.k > 1.02) canvas.setPointerCapture(event.pointerId);
  trip = glide = null;
  if (pointers.size === 1) pressed = { at, moved: false, last: at, when: performance.now(), vx: 0, vy: 0 };
  if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = { gap: Math.hypot(a.x - b.x, a.y - b.y), eye: { ...eye }, mid: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } }; if (pressed) pressed.moved = true; }
});
canvas.addEventListener("pointermove", (event) => {
  if (!sky) return;
  const at = local(event);
  if (!pointers.has(event.pointerId)) {
    if (event.pointerType !== "mouse") return;
    const over = starAt(at, 14), group = over >= 0 ? sky.places[over].group : groupAt(at);
    canvas.style.cursor = over >= 0 || inside < 0 ? "pointer" : "grab";
    canvas.title = over >= 0 ? apps[over].name : "";
    if (group !== hovered) { hovered = group; ask(); }
    return;
  }
  pointers.set(event.pointerId, at);
  if (pinch && pointers.size === 2) {
    const [a, b] = [...pointers.values()], mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
    const near = zoom(pinch.mid, pinch.eye.k * (Math.hypot(a.x - b.x, a.y - b.y) / pinch.gap), pinch.eye);
    eye = held({ ...near, x: near.x - (mid.x - pinch.mid.x) / near.k, y: near.y - (mid.y - pinch.mid.y) / near.k });
    ask();
    return;
  }
  if (!pressed) return;
  if (!pressed.moved && Math.hypot(at.x - pressed.at.x, at.y - pressed.at.y) < 7) return;
  const now = performance.now(), gone = Math.max(1, now - pressed.when);
  pressed.moved = true;
  if (eye.k > 1.001) {
    eye = held({ ...eye, x: eye.x - (at.x - pressed.last.x) / eye.k, y: eye.y - (at.y - pressed.last.y) / eye.k });
    pressed.vx = 0.6 * pressed.vx + 0.4 * ((at.x - pressed.last.x) / gone);
    pressed.vy = 0.6 * pressed.vy + 0.4 * ((at.y - pressed.last.y) / gone);
    ask();
  }
  pressed.last = at;
  pressed.when = now;
});
const released = (event) => {
  if (!pointers.delete(event.pointerId)) return;
  if (pinch) { if (pointers.size < 2) { pinch = null; pressed = null; } return; }
  const press = pressed;
  pressed = null;
  if (!press || event.type === "pointercancel") return;
  if (press.moved) {
    if (!still.matches && eye.k > 1.001 && performance.now() - press.when < 60) { glide = { x: press.vx, y: press.vy, at: performance.now() }; ask(); }
    return;
  }
  const star = starAt(press.at, event.pointerType === "touch" ? 24 : 14);
  if (star >= 0) { choose(star); return; }
  const group = groupAt(press.at);
  if (group >= 0 && group !== inside) open(group);
};
canvas.addEventListener("pointerup", released);
canvas.addEventListener("pointercancel", released);
canvas.addEventListener("pointerleave", () => { if (hovered >= 0) { hovered = -1; ask(); } });
// The wheel moves the page until the sky has been entered; a trackpad's pinch enters it.
canvas.addEventListener("wheel", (event) => {
  if (!sky || !(event.ctrlKey || event.metaKey || eye.k > 1.02)) return;
  event.preventDefault();
  trip = glide = null;
  eye = zoom(local(event), eye.k * Math.exp(-event.deltaY * (event.ctrlKey ? 0.012 : 0.0022)));
  ask();
}, { passive: false });
stage.addEventListener("keydown", (event) => {
  if (!sky) return;
  if (event.key === "Escape" && inside >= 0) { event.preventDefault(); back(); }
  const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
  if (by && panel.contains(event.target)) { event.preventDefault(); walk(by); }
});
for (const button of stage.querySelectorAll("[data-near]")) {
  button.addEventListener("click", () => {
    if (!sky) return;
    const by = Number(button.dataset.near);
    if (!by) { all(); return; }
    go({ ...zoom(middle(), (trip?.b ?? eye).k * by, trip?.b ?? eye) }, 320);
  });
}

// ---- The sky of a device, on this screen.
const chart = (from = null) => {
  sky = map(apps, console_, width, height - room.top - room.bottom);
  for (const one of sky.places) if (one) one.y += room.top;
  for (const group of sky.groups) { group.y += room.top; group.foot += room.top; }
  farthest = Math.max(4, ...sky.groups.map((group) => 46 / group.spacing));
  names.replaceChildren(...sky.groups.map((group, number) => {
    const button = element("button", "sky-name", told?.needs[group.key]?.[1] ?? group.key);
    button.type = "button";
    button.dataset.name = button.textContent;
    button.append(" ", element("small", "", window.once.number(group.stars.length)));
    button.addEventListener("click", (event) => open(number, event.detail === 0));
    return button;
  }));
  // A name stays in its own part of the sky: without its number when there is no room, then on two lines.
  halves = sky.groups.map(({ w }, number) => {
    const button = names.children[number];
    if (button.offsetWidth > w) button.classList.add("tight");
    button.style.maxWidth = `${w}px`;
    return button.offsetWidth / 2 + 2;
  });
  talls = [...names.children].map((button) => button.offsetHeight);
  inside = chosen = hovered = -1;
  panel.hidden = true;
  trip = glide = null;
  eye = whole();
  fade = still.matches ? null : { places: from, from: performance.now(), lasts: from ? 1100 : 1700 };
  ask();
};
const fit = () => {
  const box = stage.getBoundingClientRect();
  if (Math.round(box.width) === width && Math.round(box.height) === height) return false;
  width = Math.round(box.width); height = Math.round(box.height);
  // As sharp as the screen, up to what a phone draws without a pause.
  dense = Math.min(devicePixelRatio || 1, Math.sqrt(5e6 / (width * height)), 3);
  canvas.width = Math.round(width * dense); canvas.height = Math.round(height * dense);
  return true;
};
const goTo = (star, category) => {
  const at = star ? apps.findIndex((app) => app.id === star) : -1;
  if (at >= 0 && sky.places[at]) { choose(at); return; }
  const group = category ? sky.groups.findIndex((one) => one.key === category) : -1;
  if (group >= 0) open(group);
};

const read = async (name, again) => {
  const answer = await fetch(`${root}search/${name}.json`, { cache: again ? "reload" : "no-cache" });
  const found = answer.ok ? await answer.json() : {};
  if (found.schema !== 1) throw new Error(`${name} is not of schema 1`);
  return found;
};
const start = async () => {
  status.hidden = true;
  stage.setAttribute("aria-busy", "true");
  try { [facts, told] = await Promise.all([read("index"), read(lang)]); if (facts.stamp !== told.stamp) [facts, told] = await Promise.all([read("index", true), read(lang, true)]); } catch { status.hidden = false; return; } finally { stage.removeAttribute("aria-busy"); }
  if (facts.stamp !== told.stamp) told = null;
  apps = facts.apps.map(([id, name, author, category, icon, consoles, grade, , , downloads, , , left, points = 0]) => ({ id, name, author, category, icon, consoles, grade, downloads, left, points, light: magnitude(points), late: Math.random() }));
  const query = new URLSearchParams(location.search), star = decodeURIComponent(location.hash.slice(1));
  const wanted = query.get("console") ?? "";
  for (const input of devices.querySelectorAll("input")) { input.checked = input.value === wanted; if (input.checked) console_ = wanted; }
  if (!devices.querySelector("input:checked")) devices.querySelector("input").checked = true;
  devices.hidden = false;
  const row = devices.querySelector(".devices-row"), one = row.querySelector("input:checked").closest("label");
  row.scrollTo({ left: one.offsetLeft - (row.clientWidth - one.offsetWidth) / 2, behavior: "instant" });
  fit();
  chart();
  goTo(star, query.get("category"));
  new ResizeObserver(() => {
    // The bars of a phone's browser come and go: only a real change draws another sky.
    const had = { star: chosen >= 0 ? apps[chosen].id : "", category: inside >= 0 ? sky.groups[inside].key : "" };
    if (!fit()) return;
    chart();
    fade = null;
    goTo(had.star, had.category);
  }).observe(stage);
};
devices.addEventListener("change", (event) => {
  if (!sky) return;
  const before = sky.places;
  console_ = event.target.value;
  const { x, y, k } = eye, at = middle();
  chart(before.map((one) => one && { x: (one.x - x) * k + at.x, y: (one.y - y) * k + at.y }));
  say();
});
status.querySelector("button").addEventListener("click", start);
start();
