// The page that reads a visitor's memory card (site/README.md, "The card"). card-reader.js opens the files, here in the
// browser; this shows what it found. Everything it takes is asked for at the first press or the first card held over the page, the same for
// everyone and before the card is looked at: no request depends on the card, so none can tell what is on it.
import { fromEntry, fromFiles, fromHandle, journal, look } from "./card-reader.js";

const { root, home, sheets } = document.body.dataset;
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
const cards = new Map(all(".reads li", reader).map((item) => [item.dataset.on, item]));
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

// ---- What it takes to read one: about 0.6 MB, which who only passes by does not pay for. The icons, 2 MB more, are asked for
// at the same time and waited for by nobody: each takes its place in the page once there.
const picture = (address) => new Promise((give) => {
  const image = new Image();
  image.onload = () => give(image);
  image.onerror = () => give(null);
  image.src = address;
});
const load = async () => {
  const answer = await fetch(`${root}card/known.json`);
  const known = answer.ok ? await answer.json() : {};
  if (known.schema !== 2) throw new Error("card/known.json is not of schema 2");
  const icons = new Map(Object.entries(known.icons.sheets).flatMap(([console, ids]) => {
    const sheet = picture(`${root}card/icons-${console}.webp`);
    return ids.map((id, place) => [id, { sheet, place }]);
  }));
  const lists = await Promise.all([...new Set(known.apps.map((app) => app.on))].map((console) => window.once.rows(console)));
  return { known, icons,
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

const drawn = ({ known: { icons: { side, across } }, icons }, app) => {
  if (!app.tile.includes("<img")) return app.picture();
  const tile = Object.assign(element("canvas", `tile logo bare c-${app.category}`), { width: side, height: side });
  const { sheet, place } = icons.get(app.id) ?? {};
  sheet?.then((image) => {
    if (!image) return;
    tile.getContext("2d").drawImage(image, (place % across) * side, Math.floor(place / across) * side, side, side, 0, 0, side, side);
    tile.classList.remove("bare");
  });
  return tile;
};

// ---- What is said of one.
const link = (app) => { const to = element("a", "", app.name); to.href = `${sheets}app/${app.id}/`; return to; };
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
  const link_ = (id) => { const app = [found.on, ...cards.keys()].map((console) => rows.get(`${id}@${console}`)).find(Boolean); return app ? [link(app)] : []; };
  if (found.risk) said.push(element("p", "camp-why", found.state !== "same" && row.state === "up" ? words.card_risk_fixed : words.card_risk));
  const rivals = (row.rivals ?? []).filter((id) => there.has(id)).flatMap(link_);
  if (rivals.length) said.push(told(words.camp_clash, "{names}", rivals));
  // Elsewhere than on a Switch, what one needs is often in the console and not on the card.
  const missing = whole && ["switch", "switch2"].includes(found.on) ? (about.needs ?? []).filter((any) => !any.some((id) => there.has(id))).map((any) => any.flatMap(link_)).filter((any) => any.length) : [];
  for (const any of missing) said.push(told(words.card_missing, "{names}", any));
  const [after, instead] = [(about.after ?? []).flatMap(link_), (about.instead ?? []).flatMap(link_)];
  if (after.length) said.push(told(`${words.camp_after}${about.too ? ` ${words.rel_too_quiet}` : ""}`, "{name}", after));
  if (instead.length) said.push(told(words.rel_camp, "{names}", instead));
  if (about.left && !after.length && !instead.length) said.push(element("p", "camp-why", words.card_alone));
  if (found.twice.length) said.push(told(words.card_twice, "{paths}", found.twice.map(({ path: where, version }) => both(path(where), version && ` ${version}`))));
  return said;
};

const crashes = () => { const mark = element("span", "state risk"); mark.append(element("i"), words.state_risk); return mark; };
const BADGES = { late: "card_late", other: "card_other", unsure: "card_unsure", same: "card_last", newer: "card_newer" };
const line = (found, page, why) => {
  const app = page.rows.get(found.key);
  const row = app.make("h3", drawn(page, app));
  // The list says it of the author's latest file. Here it is of the visitor's.
  const state = one(".app-state", row);
  const latest = all(".state", state).at(-1);
  latest?.remove();
  const mine = element("span", `mine-is ${found.state}`, words[BADGES[found.state]]);
  state.prepend(mine);
  if (found.risk) state.prepend(crashes());
  const said = element("div", "camp-line");
  said.append(...why);
  const have = element("p", "have");
  if (found.version && found.state !== "same") have.append(words.card_have.replace("{version}", () => found.version), " ");
  if (!found.twice.length) have.append(found.paths.length ? path(found.paths[0]) : words.card_installed);
  if (have.childNodes.length) said.append(have);
  const maybe = found.maybe.map((id) => page.rows.get(`${id}@${found.on}`)).filter(Boolean).map(link);
  if (maybe.length) { const other = told(words.card_or, "{names}", maybe); other.className = "have"; said.append(other); }
  row.append(said);
  return row;
};

// ---- The page while it reads, then what it found.
const say = (text, under = "") => { title.textContent = text; hint.textContent = under; status.textContent = `${text} ${under}`; };
const shown = (names) => { for (const [name, button] of Object.entries(press)) button.hidden = !names.includes(name); };
// Whose card it is: its console lights up, the others step back.
const from = (consoles) => {
  const names = [...cards].filter(([console, item]) => item.classList.toggle("here", consoles.includes(console))).map(([, item]) => item.textContent);
  return names.length ? words.card_from.replace("{names}", () => new Intl.ListFormat(document.documentElement.lang).format(names)) : "";
};
const start = () => {
  from([]);
  title.replaceChildren(...first.title);
  hint.textContent = first.hint;
  shown(folders ? ["folder", "files"] : ["files"]);
};
let camp = {};

const show = (result, page) => {
  const { homebrews, either, others, skipped, broken, whole } = result;
  const whose = from(result.consoles);
  const there = new Set([...homebrews.map((found) => found.id), ...either.flatMap((found) => found.ids)]);
  const boxes = { mind: [], late: [], unsure: [], last: [] };
  const sorted = [...homebrews].sort((a, b) => page.rows.get(a.key).name.localeCompare(page.rows.get(b.key).name));
  // A file that may crash first.
  sorted.sort((a, b) => Number(b.risk) - Number(a.risk));
  for (const found of sorted) {
    const why = reasons(found, page, there, whole);
    const box = why.length ? "mind" : { late: "late", other: "unsure", unsure: "unsure" }[found.state] ?? "last";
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
    item.append(told(words.card_either, "{names}", names), found.path ? path(found.path) : element("span", "installed", words.card_installed));
    return item;
  }));

  const strangers = one("#others");
  one("h2 small", strangers).textContent = others.length || "";
  one(".strangers", strangers).replaceChildren(...others.map((found) => {
    const item = element("li", "");
    item.append(element("strong", "", found.name), element("span", "", found.version), path(found.path), ...(found.risk ? [crashes()] : []));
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
  if (homebrews.length) say(words.card_found.replace("{n}", homebrews.length), `${whose} ${words.card_found_text.replace("{n}", last.length)}`.trim());
  else say(words.card_none, result.read ? `${whose} ${words.card_none_text}`.trim() : words.card_empty);
  shown(homebrews.length ? [...(window.camp?.usable ? ["take"] : []), "again"] : [...(folders ? ["folder"] : []), "files"]);
  title.focus({ preventScroll: true });
};

// ---- The log. It is made here and stays here: the visitor saves or copies it, and nobody else sees it.
const logged = one("#log");
let text = "";
const log = (result, more) => {
  text = journal(result, { date: new Date().toISOString(), browser: navigator.userAgent, ...more });
  one("pre", logged).textContent = text;
  one("details", logged).open = false;
  logged.hidden = false;
};
one('[data-log="save"]').addEventListener("click", () => {
  const address = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  Object.assign(document.createElement("a"), { href: address, download: `bivouac-card-${new Date().toISOString().slice(0, 10)}.txt` }).click();
  setTimeout(() => URL.revokeObjectURL(address), 60_000);
});
const copy = one('[data-log="copy"]');
copy.hidden = !navigator.clipboard;
copy.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(text); } catch { return; }
  const before = copy.textContent;
  if (before === words.copied) return;
  copy.textContent = words.copied;
  status.textContent = words.copied;
  setTimeout(() => { copy.textContent = before; }, 2000);
});

const clear = () => { for (const box of all(".on-card")) box.hidden = true; one(".pitched", reader).hidden = true; };
let busy = false;
const run = async (picked, how) => {
  if (busy) return;
  busy = true;
  clear();
  from([]);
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
    log(result, { catalogue: page.known.date, how });
  } catch (error) {
    ground.dataset.state = "start";
    start();
    say(page ? words.card_refused : words.card_failed, page ? words.card_refused_text : "");
    log(null, { catalogue: page?.known.date, how, error: `${error.name}: ${error.message}` });
  }
  bar.hidden = true;
  busy = false;
};

// ---- The ways to give it one.
const choose = (folder) => {
  prepare();
  const input = field(folder);
  input.addEventListener("change", () => { if (input.files.length) run(async () => fromFiles(input.files), folder ? "a folder, by its files" : "files chosen one by one"); });
  input.click();
};
press.files.addEventListener("click", () => choose(false));
press.folder.addEventListener("click", async () => {
  if (!picker) { choose(true); return; }
  prepare();
  try {
    const handle = await window.showDirectoryPicker({ mode: "read", id: "card" });
    run(async () => [fromHandle(handle)], "a folder");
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
  run(async () => (entries.length ? entries.map(fromEntry) : fromFiles(files)), "dropped");
});

ground.dataset.state = "start";
start();
reader.hidden = false;
