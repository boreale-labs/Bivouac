// The page of the files and the words (site/README.md): one field finds a format by its ending or a word by its name, a
// file is read by formats-reader.js, here in the browser, and the choice of a device keeps its formats.
import { byEnding, endingOf, recognise } from "./formats-reader.js";
import { plain } from "./search-engine.js";

const one = (selector, inside = document) => inside.querySelector(selector);
const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
const element = (name, css, text) => Object.assign(document.createElement(name), { className: css, ...(text === undefined ? {} : { textContent: text }) });
const still = matchMedia("(prefers-reduced-motion: reduce)");
const MOST = 5;

const kinds = all(".kind").map((part) => {
  const devices = part.dataset.on.split(" ").filter(Boolean);
  const group = part.closest(".kinds-of");
  return { part, name: part.id, ends: part.dataset.ends.split(" "), devices, title: one("h4", part).textContent, does: one(".kind-do", part).textContent,
    on: one(".kind-on", part)?.textContent ?? one("h3", group).textContent, glyph: one(".do", part), how: one(".kind-how", part).textContent };
});
const terms = all("#words .rows > [id]").map((part) => ({ part, name: part.id, title: one("dt", part).textContent, how: one("dd", part).textContent }));
const named = new Map([...kinds, ...terms].map((it) => [it.name, it]));

// ---- A device: its formats, and those of them all.
const form = one(".kinds-for");
const picks = all("input", form);
const groups = all(".kinds-of");
const chosen = () => picks.find((pick) => pick.checked)?.value ?? "";
const sift = () => {
  const console = chosen();
  for (const { part, devices } of kinds) {
    part.hidden = Boolean(console && devices.length && !devices.includes(console));
    if (part.hidden) part.open = false;
  }
  for (const group of groups) group.hidden = !all(".kind", group).some((part) => !part.hidden);
};
const choose = (console) => {
  for (const pick of picks) pick.checked = pick.value === console;
  // Along its line only: the page stays where it is.
  const label = one("input:checked", form).closest("label"), row = label.parentElement;
  row.scrollLeft = label.offsetLeft - (row.clientWidth - label.offsetWidth) / 2;
  sift();
};
form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("change", sift);

// ---- The way to one of them: what hides it opens first.
const reach = (name, moved = true) => {
  const it = named.get(name);
  if (!it) return false;
  if (it.devices?.length && it.part.hidden) choose("");
  const drawer = it.part.closest("details");
  drawer.open = true;
  for (const other of all(".asked-for")) other.classList.remove("asked-for");
  it.part.classList.add("asked-for");
  it.part.scrollIntoView({ block: it.devices ? "start" : "center", behavior: moved && !still.matches ? "smooth" : "instant" });
  if (moved) one("summary", drawer).focus({ preventScroll: true });
  return true;
};
document.addEventListener("click", (event) => {
  const way = event.target.closest('main a[href^="#"]');
  if (!way || event.metaKey || event.ctrlKey || event.shiftKey || !reach(way.hash.slice(1))) return;
  event.preventDefault();
  history.pushState(null, "", way.hash);
});
const arrive = () => location.hash.length > 1 && reach(decodeURIComponent(location.hash.slice(1)), false);
addEventListener("hashchange", arrive);
addEventListener("popstate", arrive);

const asked = new URLSearchParams(location.search).get("console");
let last = "";
try { last = localStorage.getItem("bivouac-console") || ""; } catch { /* None kept. */ }
const first = asked ?? last;
if (first && picks.some((pick) => pick.value === first)) choose(first);
if (!arrive() && asked) one("#files").scrollIntoView({ behavior: "instant" });

// ---- The field: an ending, a file's name or a word.
const ground = one(".asker");
const ask = one(".ask-in", ground);
const field = one("#ask-field");
const status = one(".ask-said", ground);
const list = one(".ask-found", ground);
const sign = one(".signpost text", ground);
const usual = sign.textContent;
ground.classList.toggle("touch", !matchMedia("(hover: hover) and (pointer: fine)").matches);

const light = (it) => {
  ground.classList.toggle("lit", Boolean(it));
  sign.textContent = it?.devices ? it.title.split(",")[0].slice(0, 9) : usual;
};
const line = (it, whole) => {
  const item = element("li"), way = element("a");
  way.href = `#${it.name}`;
  way.append(element("strong", "", it.title));
  if (it.devices) way.append(element("small", "", `${it.does} · ${it.on}`));
  if (whole || !it.devices) way.append(element("span", whole ? "told" : "", it.how));
  item.append(way);
  return item;
};
const show = (said, found) => {
  status.replaceChildren(...said);
  list.replaceChildren(...found.slice(0, MOST).map((it) => line(it, found.length === 1)));
  light(found[0]);
};
const strangers = () => show([element("strong", "", ground.dataset.none), element("span", "", ground.dataset.noneText)], []);

const words = terms.map((it) => [plain(it.title), it]);
const search = () => {
  const asked = plain(field.value.trim());
  if (!asked) return show([], []);
  const ending = asked.replace(/^\*?\./, ""), of = /[.]/.test(asked) ? endingOf(asked) : ending;
  const exact = new Set([...byEnding(of), of]);
  const formats = kinds.filter((it) => exact.has(it.name) || it.ends.some((end) => end === `.${of}` || end === asked));
  if (!formats.length && ending.length > 1) formats.push(...kinds.filter((it) => it.ends.some((end) => end.startsWith(`.${ending}`))));
  // The device chosen comes first: the same ending is another file elsewhere.
  const console = chosen();
  formats.sort((a, b) => b.devices.includes(console) - a.devices.includes(console));
  const at = (title) => title.split(/[^\p{L}\p{N}]+/u).some((word) => word.startsWith(asked)) || title.startsWith(asked);
  const found = [...formats, ...(asked.length > 1 ? words.filter(([title, it]) => at(title) || plain(it.title).includes(asked) || it.name === asked).map(([, it]) => it) : [])];
  if (!found.length) return strangers();
  return show(formats.length > 1 && formats.some((it) => it.ends[0] === formats[0].ends[0] && it !== formats[0]) ? [element("span", "", ground.dataset.several)] : [], found);
};
field.addEventListener("input", search);
// From the site's search, an ending that several devices have (search.js).
const from = new URLSearchParams(location.search).get("q");
if (from) { field.value = from; search(); }
ask.addEventListener("submit", (event) => { event.preventDefault(); one("a", list)?.click(); });

// ---- A file, chosen or held over the page. Its first bytes are read here; nothing of it leaves.
const open = async (file) => {
  field.value = "";
  const read = async (from, to) => new Uint8Array(await file.slice(from, to).arrayBuffer());
  let result = { found: byEnding(endingOf(file.name)), inside: [] };
  try { result = await recognise({ name: file.name, size: file.size, read }); } catch { /* It could not be read: its name says what it can. */ }
  const found = result.found.map((name) => named.get(name)).filter(Boolean), held = result.inside.map((name) => named.get(name)).filter(Boolean);
  if (!found.length) { strangers(); status.prepend(element("code", "", file.name)); return; }
  const said = [element("code", "", file.name)];
  if (held.length) said.push(element("span", "", ground.dataset.inside)); else if (found.length > 1) said.push(element("span", "", ground.dataset.several));
  show(said, held.length ? held : found);
};
const input = Object.assign(document.createElement("input"), { type: "file" });
one('[data-do="file"]', ask).addEventListener("click", () => input.click());
input.addEventListener("change", () => { if (input.files[0]) open(input.files[0]); input.value = ""; });
const holds = (event) => event.dataTransfer?.types.includes("Files");
let depth = 0;
addEventListener("dragenter", (event) => { if (holds(event)) { depth += 1; ground.classList.add("over"); } });
addEventListener("dragleave", (event) => { if (holds(event)) { depth -= 1; if (depth <= 0) { depth = 0; ground.classList.remove("over"); } } });
addEventListener("dragover", (event) => { if (holds(event)) event.preventDefault(); });
addEventListener("drop", (event) => {
  if (!holds(event)) return;
  event.preventDefault();
  depth = 0;
  ground.classList.remove("over");
  if (event.dataTransfer.files[0]) { open(event.dataTransfer.files[0]); ground.scrollIntoView({ block: "nearest" }); }
});
