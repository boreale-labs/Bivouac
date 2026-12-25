// The page that reads a visitor's SD card (site/README.md, "The card"). card-reader.js opens the files, here in the
// browser; this shows what it found. Everything it takes is asked for at the first press or the first card held over the page, the same for
// everyone and before the card is looked at: no request depends on the card, so none can tell what is on it.
import { fromEntry, fromFiles, fromHandle, look } from "./card-reader.js";

const { root, home } = document.body.dataset;
const one = (selector, inside = document) => inside.querySelector(selector);
const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
const element = (name, css, text) => Object.assign(document.createElement(name), { className: css, ...(text === undefined ? {} : { textContent: text }) });

const reader = one("#reader");
const ground = one(".reader");
const words = JSON.parse(reader.dataset.words);
const press = Object.fromEntries(all("[data-do]", reader).map((button) => [button.dataset.do, button]));
const title = one(".campsite-said", reader);
const hint = one(".reader-hint", reader);
const bar = one(".reader-done", reader);
const status = one('[role="status"]', reader);
const first = { title: [...title.childNodes], hint: hint.textContent };

// ---- What this browser can do. A folder is best; some say "upload" for it, which it is not.
const picker = "showDirectoryPicker" in window;
const field = (folder) => Object.assign(document.createElement("input"), { type: "file", multiple: true, webkitdirectory: folder });
const folders = picker || "webkitdirectory" in HTMLInputElement.prototype;
const canDrop = matchMedia("(hover: hover) and (pointer: fine)").matches;
ground.classList.toggle("touch", !canDrop);
one('[data-note="folder"]', reader).hidden = folders;
one('[data-note="upload"]', reader).hidden = picker || !folders;
press.files.classList.toggle("primary", !folders);

// ---- What it takes to read one: about 0.7 MB, which who only passes by does not pay for.
const picture = async (address) => {
  const image = new Image();
  image.src = address;
  await image.decode();
  return image;
};
const load = async () => {
  const answer = await fetch(`${root}card/known.json`);
  const known = answer.ok ? await answer.json() : {};
  if (known.schema !== 1) throw new Error("card/known.json is not of schema 1");
  const [icons, ...lists] = await Promise.all([known.icons.ids.length ? picture(`${root}card/icons.webp`).catch(() => null) : null,
    ...[...new Set(known.apps.map((app) => app.on))].map((console) => window.once.rows(console))]);
  return { known, icons, at: new Map(known.icons.ids.map((id, place) => [id, place])),
    rows: new Map(lists.flat().map((app) => [app.key, app])), facts: new Map(known.apps.map((app) => [`${app.id}@${app.on}`, app])) };
};
let loading = null;
const prepare = () => {
  if (loading) return;
  loading = load();
  loading.catch(() => {});
  window.camp?.ready();
  document.fonts.load('400 1rem "JetBrains Mono"').catch(() => {});
};

const drawn = ({ known: { icons: { side, across } }, icons, at }, app) => {
  if (!app.tile.includes("<img")) return app.picture();
  const tile = Object.assign(element("canvas", `tile logo${icons && at.has(app.id) ? "" : ` bare c-${app.category}`}`), { width: side, height: side });
  const place = at.get(app.id);
  if (icons && place !== undefined) tile.getContext("2d").drawImage(icons, (place % across) * side, Math.floor(place / across) * side, side, side, 0, 0, side, side);
  return tile;
};

// ---- What is said of one.
const link = (app) => { const to = element("a", "", app.name); to.href = `${home}app/${app.id}/`; return to; };
const told = (sentence, mark, parts) => {
  const line = element("p", "camp-why");
  const [before, after = ""] = sentence.split(mark);
  line.append(before, ...parts.flatMap((part, at) => (at ? [", ", part] : [part])), after);
  return line;
};
const both = (...parts) => { const group = document.createDocumentFragment(); group.append(...parts.filter(Boolean)); return group; };
const path = (text) => element("code", "path", text);

const reasons = (found, { rows, facts }, there, whole) => {
  const row = rows.get(found.key);
  const about = facts.get(found.key);
  const said = [];
  const link_ = (id) => { const app = rows.get(`${id}@${found.on}`) ?? rows.get(`${id}@switch`) ?? rows.get(`${id}@switch2`); return app ? [link(app)] : []; };
  if (found.risk) said.push(element("p", "camp-why", found.state !== "same" && row.state === "up" ? words.card_risk_fixed : words.card_risk));
  const rivals = (row.rivals ?? []).filter((id) => there.has(id)).flatMap(link_);
  if (rivals.length) said.push(told(words.camp_clash, "{names}", rivals));
  const missing = whole ? (about.needs ?? []).filter((any) => !any.some((id) => there.has(id))).map((any) => any.flatMap(link_)).filter((any) => any.length) : [];
  for (const any of missing) said.push(told(words.card_missing, "{names}", any));
  const [after, instead] = [(about.after ?? []).flatMap(link_), (about.instead ?? []).flatMap(link_)];
  if (after.length) said.push(told(`${words.camp_after}${about.too ? ` ${words.rel_too_quiet}` : ""}`, "{name}", after));
  if (instead.length) said.push(told(words.rel_camp, "{names}", instead));
  if (about.left && !after.length && !instead.length) said.push(element("p", "camp-why", words.card_alone));
  if (found.twice.length) said.push(told(words.card_twice, "{paths}", found.twice.map(({ path: where, version }) => both(path(where), version && ` ${version}`))));
  return said;
};

const BADGES = { late: "card_late", other: "card_other", unsure: "card_unsure", same: "card_last", newer: "card_newer" };
const line = (found, page, why) => {
  const app = page.rows.get(found.key);
  const row = app.make("h3", drawn(page, app));
  // The list says it of the author's latest file. Here it is of the visitor's.
  const state = one(".app-state", row);
  const latest = all(".state, .danger", state).filter((mark) => mark.matches(".state") || app.state === "risk").at(-1);
  latest?.remove();
  // A risk comes before the rest, as everywhere on the site.
  const mine = element("span", `mine-is ${found.state}`, words[BADGES[found.state]]);
  const risk = all(".danger", state).at(-1);
  if (risk) risk.after(mine);
  else state.prepend(mine);
  if (found.risk) state.prepend(element("span", "danger crash", words.state_risk));
  const said = element("div", "camp-line");
  said.append(...why);
  const have = element("p", "have");
  if (found.version && found.state !== "same") have.append(words.card_have.replace("{version}", () => found.version), " ");
  if (!found.twice.length) have.append(path(found.paths[0]));
  if (have.childNodes.length) said.append(have);
  row.append(said);
  return row;
};

// ---- The page while it reads, then what it found.
const say = (text, under = "") => { title.textContent = text; hint.textContent = under; status.textContent = `${text} ${under}`; };
const shown = (names) => { for (const [name, button] of Object.entries(press)) button.hidden = !names.includes(name); };
const start = () => {
  title.replaceChildren(...first.title);
  hint.textContent = first.hint;
  shown(folders ? ["folder", "files"] : ["files"]);
};
let camp = {};

const show = (result, page) => {
  const { homebrews, either, others, skipped, broken, whole } = result;
  const there = new Set([...homebrews.map((found) => found.id), ...either.flatMap((found) => found.ids)]);
  const boxes = { mind: [], late: [], unsure: [], last: [] };
  const sorted = [...homebrews].sort((a, b) => page.rows.get(a.key).name.localeCompare(page.rows.get(b.key).name));
  // The gravest first (site_parts.py, order).
  const grave = (found) => Math.floor((page.rows.get(found.key).risk ?? 0) / 10);
  sorted.sort((a, b) => grave(b) - grave(a));
  for (const found of sorted) {
    const why = reasons(found, page, there, whole);
    const app = page.rows.get(found.key);
    const box = why.length || app.danger ? "mind" : { late: "late", other: "unsure", unsure: "unsure" }[found.state] ?? "last";
    boxes[box].push(line(found, page, why));
  }
  for (const [name, list] of Object.entries(boxes)) {
    const box = one(`#${name}`);
    one(".apps", box).replaceChildren(...list);
    one("h2 small", box).textContent = list.length;
    box.hidden = !list.length && !(name === "unsure" && either.length);
  }
  one("#unsure h2 small").textContent = boxes.unsure.length + either.length;
  one("#unsure .either").replaceChildren(...either.map((found) => {
    const item = element("li", "");
    const names = found.ids.map((id) => page.rows.get(`${id}@${found.on}`)).filter(Boolean).map(link);
    item.append(told(words.card_either, "{names}", names), path(found.path));
    return item;
  }));

  const strangers = one("#others");
  one("h2 small", strangers).textContent = others.length || "";
  one(".strangers", strangers).replaceChildren(...others.map((found) => {
    const item = element("li", "");
    item.append(element("strong", "", found.name), element("span", "", found.version), path(found.path), ...(found.risk ? [element("span", "danger crash", words.state_risk)] : []));
    return item;
  }));
  const left = one(".skipped", strangers);
  left.hidden = !(skipped + broken);
  one("span", left).textContent = [skipped ? words.card_skipped.replace("{n}", skipped) : "", broken ? words.card_broken.replace("{n}", broken) : ""].filter(Boolean).join(" ");
  strangers.hidden = !others.length && left.hidden;

  const last = homebrews.filter((found) => ["same", "newer"].includes(found.state));
  // The camp then tells of what is newer than the card, not than the last visit.
  camp = Object.fromEntries(homebrews.map((found) => [found.key, ["same", "newer", "unsure"].includes(found.state) ? page.rows.get(found.key).version : found.version]));
  const pitched = one(".pitched", reader);
  const tent = one("#tents-of-a-card").content;
  pitched.replaceChildren(...sorted.map((found, at) => {
    const item = document.createElement("li");
    const to = link(page.rows.get(found.key));
    const small = tent.cloneNode(true).firstElementChild;
    const bright = last.includes(found) && !found.risk;
    small.classList.add(bright ? "lit" : "dark", `size-${(found.id.length + at) % 3}`);
    to.replaceChildren(small, element("span", "", to.textContent));
    item.append(to);
    return item;
  }));
  pitched.hidden = !homebrews.length;
  ground.dataset.state = homebrews.length ? "found" : "start";
  if (homebrews.length) say(words.card_found.replace("{n}", homebrews.length), words.card_found_text.replace("{n}", last.length));
  else say(words.card_none, result.read ? words.card_none_text : words.card_empty);
  shown(homebrews.length ? [...(window.camp?.usable ? ["take"] : []), "again"] : [...(folders ? ["folder"] : []), "files"]);
  title.focus({ preventScroll: true });
};

const clear = () => { for (const box of all(".on-card")) box.hidden = true; one(".pitched", reader).hidden = true; };
let busy = false;
const run = async (picked) => {
  if (busy) return;
  busy = true;
  clear();
  shown([]);
  ground.dataset.state = "reading";
  prepare();
  say(words.card_ready);
  bar.removeAttribute("value");
  bar.hidden = false;
  let page = null;
  try {
    loading = loading.catch(load);      // Asked again if it had failed.
    page = await loading;
    say(words.card_reading);
    const result = await look(await picked(), page.known, (done, total) => { bar.max = total || 1; bar.value = done; });
    bar.hidden = true;
    show(result, page);
  } catch {
    ground.dataset.state = "start";
    start();
    say(page ? words.card_refused : words.card_failed, page ? words.card_refused_text : "");
  }
  bar.hidden = true;
  busy = false;
};

// ---- The ways to give it one.
const choose = (folder) => {
  prepare();
  const input = field(folder);
  input.addEventListener("change", () => { if (input.files.length) run(async () => fromFiles(input.files)); });
  input.click();
};
press.files.addEventListener("click", () => choose(false));
press.folder.addEventListener("click", async () => {
  if (!picker) { choose(true); return; }
  prepare();
  try {
    const handle = await window.showDirectoryPicker({ mode: "read", id: "card" });
    run(async () => [fromHandle(handle)]);
  } catch (error) {
    if (error.name !== "AbortError") say(words.card_refused, words.card_refused_text);
  }
});
press.again.addEventListener("click", () => { clear(); ground.dataset.state = "start"; start(); title.focus(); });
press.take.addEventListener("click", () => {
  if (!window.camp.take(camp)) return;
  shown(["camp", "again"]);
  hint.textContent = words.card_taken;
  status.textContent = words.card_taken;
  press.camp.focus();
});

// Dropped anywhere on the page: a card missed by a finger's width must not be opened by the browser instead.
let over = 0;
const held = (event) => event.dataTransfer?.types.includes("Files");
const leave = () => { over = 0; ground.classList.remove("over"); };
addEventListener("dragenter", (event) => { if (held(event)) { event.preventDefault(); over += 1; prepare(); ground.classList.toggle("over", !busy); } });
addEventListener("dragleave", (event) => { if (held(event) && (over -= 1) <= 0) leave(); });
addEventListener("dragover", (event) => { if (held(event)) { event.preventDefault(); event.dataTransfer.dropEffect = "copy"; } });
addEventListener("drop", (event) => {
  if (!held(event)) return;
  event.preventDefault();
  leave();
  // The browser forgets them once this function ends.
  const entries = [...event.dataTransfer.items].filter((item) => item.kind === "file").map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
  const files = [...event.dataTransfer.files];
  run(async () => (entries.length ? entries.map(fromEntry) : fromFiles(files)));
});

ground.dataset.state = "start";
start();
reader.hidden = false;
