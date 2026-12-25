// Reads a console's SD card in the browser (card.js shows what it finds): which programs are there, what each says of
// itself, and which homebrew of Bivouac it is. It opens files to read them, a few kilobytes each, and has no way to
// send or write anything. Nothing here touches the page, so tests/test_card.py runs it with Node.js.

const PROGRAM = /\.(nro|ovl)$/i;
const MODULE = /^[0-9a-f]{16}$/i;
const DEEP = 3;                 // folders under switch/ that are looked into
const MOST = 5000;              // programs read at most
const LARGEST = 512 * 1024 * 1024;   // a file larger than this is not compared whole
// What Bivouac does not speak of (docs/rules.md, "Refused"): counted, never named.
const REFUSED = /sig(?:nature)?s?[ ._-]?patch|sys[ ._-]?patch|firmware|(?:^|[^a-z])keys?(?![a-z])|(?:prod|title|dev)[ ._-]?keys?|lockpick|tinfoil|\b(?:nsp|xci|nsz) ?shop/i;

// ---- The card, whichever way the browser gives it: {name, folder, children(), file()}.

export const fromHandle = (handle) => ({
  name: handle.name, folder: handle.kind === "directory",
  children: async () => { const found = []; for await (const one of handle.values()) found.push(fromHandle(one)); return found; },
  file: () => handle.getFile(),
});

export const fromEntry = (entry) => ({
  name: entry.name, folder: entry.isDirectory,
  children: async () => {
    const reader = entry.createReader();
    const found = [];
    for (;;) {                  // A hundred at a time, until none is left.
      const some = await new Promise((give, fail) => { reader.readEntries(give, fail); });
      if (!some.length) return found;
      found.push(...some.map(fromEntry));
    }
  },
  file: () => new Promise((give, fail) => { entry.file(give, fail); }),
});

// Files chosen one by one, or a folder's, each with its path.
export const fromFiles = (files) => {
  const top = new Map();
  for (const file of files) {
    const parts = (file.webkitRelativePath || file.name).split("/");
    let inside = top;
    for (const part of parts.slice(0, -1)) {
      if (!inside.has(part)) inside.set(part, new Map());
      inside = inside.get(part);
    }
    inside.set(parts.at(-1), file);
  }
  const nodes = (inside) => [...inside].map(([name, held]) => (held instanceof Map
    ? { name, folder: true, children: async () => nodes(held) }
    : { name, folder: false, file: async () => held }));
  return nodes(top);
};

// ---- Where the programs are. Only switch/, atmosphere/contents/ and the card's own .nro are looked at.

const named = (nodes, name) => nodes.find((node) => node.folder && node.name.toLowerCase() === name);

export async function programs(picked) {
  const found = [];
  let whole = false;            // The background programs were looked for too.
  const add = (node, path, more = {}) => { if (found.length < MOST) found.push({ node, path, deep: 0, ...more }); };
  const walk = async (folder, path, deep) => {
    for (const node of await folder.children()) {
      if (node.name.startsWith(".") && node.name !== ".overlays") continue;       // macOS leaves ._ files.
      if (!node.folder) { if (PROGRAM.test(node.name)) add(node, path + node.name, { deep }); }
      else if (deep < DEEP) await walk(node, `${path}${node.name}/`, deep + 1);
    }
  };
  const modules = async (contents, path) => {
    whole = true;
    for (const title of await contents.children()) {
      if (!title.folder || !MODULE.test(title.name)) continue;
      const main = (await title.children()).find((node) => !node.folder && node.name.toLowerCase() === "exefs.nsp");
      if (main) add(main, `${path}${title.name}/${main.name}`, { module: title.name.toUpperCase() });
    }
  };
  const card = async (nodes, path = "") => {
    const [programs_, system] = [named(nodes, "switch"), named(nodes, "atmosphere")];
    if (!programs_ && !system) return false;
    for (const node of nodes) if (!node.folder && PROGRAM.test(node.name) && !node.name.startsWith(".")) add(node, path + node.name);
    if (programs_) await walk(programs_, `${path}${programs_.name}/`, 0);
    if (system) await atmosphere(system, path);
    return true;
  };
  const atmosphere = async (system, path) => {
    const contents = named(await system.children(), "contents");
    if (contents) await modules(contents, `${path}${system.name}/${contents.name}/`);
  };

  if (await card(picked)) return { found, whole };
  for (const node of picked) {
    const path = `${node.name}/`;
    if (!node.folder) { if (PROGRAM.test(node.name) && !node.name.startsWith(".")) add(node, node.name); continue; }
    const inside = await node.children();
    if (await card(inside)) continue;
    if (named(inside, "contents")) { await atmosphere(node, ""); continue; }
    if (node.name.toLowerCase() === "contents" && inside.some((one) => one.folder && MODULE.test(one.name))) { await modules(node, path); continue; }
    // A copy of the card in a folder of this one; failing that, a folder of programs.
    let copy = false;
    for (const one of inside.filter((other) => other.folder && !other.name.startsWith(".")).slice(0, 60)) {
      if (copy || inside.some((other) => PROGRAM.test(other.name))) break;
      copy = await card(await one.children(), `${one.name}/`);
    }
    if (!copy) await walk(node, path, 0);
  }
  return { found, whole };
}

// ---- What a program says of itself: the same reading as tools/programs.py and tools/content.py, a piece at a time.

const piece = async (file, at, size) => new DataView(await file.slice(at, at + size).arrayBuffer());
const word = (view, at) => (at >= 0 && at + 4 <= view.byteLength ? view.getUint32(at, true) : 0);
const magic = (view, at) => (at >= 0 && at + 4 <= view.byteLength ? String.fromCharCode(...new Uint8Array(view.buffer, view.byteOffset + at, 4)) : "");
const large = (view, at) => word(view, at) + word(view, at + 4) * 2 ** 32;
const written = (view, at, size) => {
  if (at + size > view.byteLength) return "";
  const bytes = new Uint8Array(view.buffer, view.byteOffset + at, size);
  const end = bytes.indexOf(0);
  return new TextDecoder().decode(end < 0 ? bytes : bytes.subarray(0, end)).trim();
};

// The marks after the MOD0 header: libnx's since system 21.0.0, and the console it was built for.
const marks = (view, at) => {
  const found = new Map();
  if (magic(view, at) !== "MOD0") return { mark: "unknown", second: null };
  for (let here = at + 0x1c; here < at + 0x1c + 12 * 12; here += 12) {
    const name = magic(view, here);
    if (!/^(LNY|OUN|OTL)/.test(name)) break;
    found.set(name, word(view, here + 4));
  }
  const libnx = found.has("LNY0");
  return { mark: found.get("LNY2") >= 1 ? "current" : libnx ? "old" : "unknown", second: found.has("OUN0") ? found.get("OUN0") === 2 : libnx ? false : null };
};

// The start of an LZ4 block, `most` bytes of it once open.
const lz4 = (packed, most) => {
  const out = new Uint8Array(most);
  let [at, to] = [0, 0];
  const longer = (length) => { let more = 255; while (length >= 15 && more === 255 && at < packed.length) { more = packed[at++]; length += more; } return length; };
  while (at < packed.length && to < most) {
    const token = packed[at++];
    const plain = longer(token >> 4);
    for (let left = plain; left > 0 && to < most && at < packed.length; left -= 1) out[to++] = packed[at++];
    if (to >= most || at + 2 > packed.length) break;
    const back = packed[at] | (packed[at + 1] << 8);
    at += 2;
    if (!back || back > to) break;
    for (let left = longer(token & 15) + 4; left > 0 && to < most; left -= 1, to += 1) out[to] = out[to - back];
  }
  return new DataView(out.buffer, 0, to);
};

const START = 0x4000;           // of a program's code: its MOD0 header is in the first instructions
async function background(file) {
  const head = await piece(file, 0, 0x1000);
  const [count, names] = [word(head, 4), 0x10 + 0x18 * word(head, 4)];
  if (count > 64) return { mark: "unknown", second: null };
  for (let at = 0x10; at < names; at += 0x18) {
    if (written(head, names + word(head, at + 0x10), 5) !== "main") continue;
    const main = names + word(head, 8) + large(head, at);
    const nso = await piece(file, main, 0x100);
    if (magic(nso, 0) !== "NSO0") break;
    const code = await piece(file, main + word(nso, 0x10), START);
    const image = word(nso, 0xc) & 1 ? lz4(new Uint8Array(code.buffer), START) : code;
    return marks(image, word(image, 4));
  }
  return { mark: "unknown", second: null };
}

export async function read(file) {
  const none = { name: "", author: "", version: "", size: file.size, mark: "unknown", second: null };
  const head = await piece(file, 0, 0x80);
  if (magic(head, 0) === "PFS0") return { ...none, ...await background(file) };
  if (magic(head, 0x10) !== "NRO0") return { ...none, broken: true };
  const said = marks(await piece(file, word(head, 4), 0x1c + 12 * 12), 0);
  const assets = await piece(file, word(head, 0x18), 0x38);
  const at = word(head, 0x18) + large(assets, 0x18);
  if (magic(assets, 0) !== "ASET" || !large(assets, 0x20)) return { ...none, ...said };
  const card = await piece(file, at, 0x3070);
  for (let language = 0; language < 16; language += 1) {
    const name = written(card, 0x300 * language, 0x200);
    if (name) return { ...none, ...said, name, author: written(card, 0x300 * language + 0x200, 0x100), version: written(card, 0x3060, 0x10) };
  }
  return { ...none, ...said, version: written(card, 0x3060, 0x10) };
}

const fingerprint = async (file) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", await file.arrayBuffer()))].map((one) => one.toString(16).padStart(2, "0")).join("");

// ---- Versions, which authors write as they like. -1: `one` is the older; null: nothing to compare.

export const numbers = (version) => {
  const found = (version.replace(/^\D*/, "").split(/[-+ ]/)[0].match(/\d+/g) ?? []).map(Number);
  while (found.length && !found.at(-1)) found.pop();
  // 12.02.2025 is a day: the year first.
  return found.length === 3 && found[2] >= 2000 && found[0] <= 31 ? [found[2], found[0], found[1]] : found;
};
export const compare = (one, other) => {
  const [a, b] = [numbers(one), numbers(other)];
  if (!a.length || !b.length) return null;
  for (let at = 0; at < Math.max(a.length, b.length); at += 1) if ((a[at] ?? 0) !== (b[at] ?? 0)) return (a[at] ?? 0) < (b[at] ?? 0) ? -1 : 1;
  return 0;
};

// ---- Which homebrew of Bivouac a program is (known.json, made by tools/card_page.py).

const plain = (text) => text.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const stem = (name) => plain(name.replace(/\.\w+$/, "").replace(/[-_ ]?v?\d+(\.\d+)+.*$/i, ""));

export const prepare = ({ apps }) => apps.flatMap((app) => app.programs.map(([file, name, author, version, size, digest, follows], at) => ({
  id: app.id, on: app.on, key: `${app.id}@${app.on}`, at, module: MODULE.test(file) ? file : "", file: stem(file), name: plain(name), author: plain(author), version, size, digest, follows,
})));

const alike = (own, entry) => {
  const near = own.name && entry.name && own.name.length > 3 && entry.name.length > 3 && (own.name.startsWith(entry.name) || entry.name.startsWith(own.name));
  return (own.name && own.name === entry.name ? 3 : near ? 1 : 0) + (own.author && own.author === entry.author ? 2 : 0) + (own.file && own.file === entry.file ? 2 : 0);
};

async function recognise(program, file, entries) {
  const pool = entries.filter((entry) => entry.module === (program.module ?? ""));
  const sized = pool.filter((entry) => entry.digest && entry.size === program.size);
  let digest = "";
  if (sized.length && program.size <= LARGEST) digest = await fingerprint(file);
  let hits = sized.filter((entry) => digest.startsWith(entry.digest));
  const same = hits.length > 0;
  if (!same && program.module) hits = pool;
  else if (!same) {
    const own = { name: plain(program.name), author: plain(program.author), file: stem(program.path.split("/").at(-1)) };
    const scores = pool.map((entry) => alike(own, entry));
    const best = Math.max(0, ...scores);
    // A file's name alone is enough only when the program says no other.
    if (best >= (own.name ? 3 : 2)) hits = pool.filter((_, at) => scores[at] === best);
  }
  const console_ = program.second ? "switch2" : "switch";
  if (hits.some((entry) => entry.on === console_)) hits = hits.filter((entry) => entry.on === console_);
  return { hits, same };
}

const judge = (program, entry, same) => {
  if (same) return "same";
  const differs = Boolean(entry.digest);
  const order = entry.version && program.version ? compare(program.version, entry.version) : null;
  if (order) return order < 0 ? "late" : "newer";
  // The same number, on another file: believed when the author's numbers follow the releases.
  if (order === 0 && (entry.follows || !differs)) return entry.follows ? "same" : "unsure";
  return differs ? "other" : "unsure";
};

const BEST = ["newer", "same", "late", "other", "unsure"];
const sum = (states) => ["late", "other"].find((one) => states.includes(one)) ?? (states.includes("newer") ? "newer" : states.includes("same") ? "same" : "unsure");

// The whole reading. `known`: known.json; `told(done, total)` as it goes.
export async function look(picked, known, told = () => {}) {
  const entries = prepare(known);
  const { found, whole } = await programs(picked);
  const read_ = [];
  let [done, broken] = [0, 0];
  told(0, found.length);
  for (const { node, ...where } of found) {
    try {
      const file = await node.file();
      const program = { ...where, ...await read(file) };
      if (program.broken) broken += 1;
      else read_.push({ ...program, ...await recognise(program, file, entries) });
    } catch { broken += 1; }    // Unplugged, or damaged: the others are read all the same.
    told(done += 1, found.length);
  }

  // Several homebrews can share a background program's number: the one whose other files are there.
  const sure = new Set(read_.filter((one) => new Set(one.hits.map((hit) => hit.id)).size === 1).map((one) => one.hits[0].id));
  const homebrews = new Map();
  const [either, others] = [[], []];
  let skipped = 0;
  for (const one of read_) {
    let { hits } = one;
    if (new Set(hits.map((hit) => hit.id)).size > 1 && hits.some((hit) => sure.has(hit.id))) hits = hits.filter((hit) => sure.has(hit.id));
    const ids = [...new Set(hits.map((hit) => hit.id))];
    if (!ids.length) {
      const name = one.name || one.path.split("/").at(-1);
      if (one.module || REFUSED.test(`${one.path} ${one.name}`)) skipped += 1;
      else if (one.deep <= 1) others.push({ name, version: one.version, path: one.path, risk: one.mark === "old" });
    } else if (ids.length > 1) either.push({ ids, on: hits[0].on, path: one.path, risk: one.mark === "old" });
    else {
      const [hit] = hits;
      if (!homebrews.has(hit.key)) homebrews.set(hit.key, { key: hit.key, id: hit.id, on: hit.on, files: [] });
      homebrews.get(hit.key).files.push({ at: hit.at, module: hit.module, path: one.path, version: one.version, mark: one.mark, state: judge(one, hit, one.same) });
    }
  }
  return {
    whole, read: read_.length, broken, skipped, either, others: others.sort((a, b) => a.name.localeCompare(b.name)),
    homebrews: [...homebrews.values()].map(({ files, ...app }) => {
      const each = Map.groupBy ? Map.groupBy(files, (one) => one.at) : files.reduce((all, one) => all.set(one.at, [...(all.get(one.at) ?? []), one]), new Map());
      const best = [...each.values()].map((copies) => [...copies].sort((a, b) => BEST.indexOf(a.state) - BEST.indexOf(b.state))[0]);
      const state = sum(best.map((one) => one.state));
      const main = best.find((one) => one.state === state && one.version) ?? best.find((one) => one.version);
      return { ...app, state, version: main?.version ?? "", risk: best.some((one) => one.mark === "old"), paths: files.map((one) => one.path),
        twice: [...each.values()].filter((copies) => copies.length > 1).flatMap((copies) => copies.map(({ path, version }) => ({ path, version }))) };
    }),
  };
}
