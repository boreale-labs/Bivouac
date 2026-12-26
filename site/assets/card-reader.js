// Reads a console's memory card in the browser (card.js shows what it finds): which programs are there, what each says of
// itself, and which homebrew of Bivouac it is. It opens files to read them, a few kilobytes each, and has no way to
// send or write anything. Nothing here touches the page, so tests/test_card.py runs it with Node.js.

const PROGRAM = /\.(nro|ovl)$/i;
const MODULE = /^[0-9a-f]{16}$/i;
// A program chosen by itself, out of its folder: only its name says whose it is.
const ALONE = [["switch", PROGRAM], ["n3ds", /\.(3dsx|3gx|firm)$/i], ["wiiu", /\.(wuhb|rpx|wps|wms)$/i], ["wii", /\.(dol|elf)$/i], ["psp", /\.(pbp|prx)$/i]];
const HIDDEN = /^[0-9a-f]{32}$/i;    // the two folders a 3DS keeps its titles under
const LOW = /^[0-9a-f]{8}$/i;
const BOUGHT = /^(?:[UN][A-Z]|S[CL])[A-Z]{2}\d{5}/i;      // a PSP game bought, or a PlayStation one: its folder has its number
const DEEP = 3;                 // folders under switch/ that are looked into
const MOST = 5000;              // programs read at most
const LARGEST = 512 * 1024 * 1024;   // a file larger than this is not compared whole
// What Bivouac does not speak of (docs/rules.md, "Refused"): counted, never named.
const REFUSED = /sig(?:nature)?s?[ ._-]?patch|sys[ ._-]?patch|firmware|(?:^|[^a-z])keys?(?![a-z])|(?:prod|title|dev)[ ._-]?keys?|lockpick|tinfoil|free ?shop|\bh-?shop|\b3hs\b|\b(?:nsp|xci|nsz) ?shop/i;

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

// ---- Where the programs are. Each console has its own folders, and nothing else is looked at: so they tell whose card it is.

const named = (nodes, name) => nodes.find((node) => node.folder && node.name.toLowerCase() === name);
const seen = (node) => !node.name.startsWith(".") || node.name === ".overlays";     // macOS leaves ._ files.
const lower = (node) => node.name.toLowerCase();

export async function programs(picked) {
  const found = [];
  let whole = false;            // The background programs were looked for too.
  const add = (on, node, path, more = {}) => { if (found.length < MOST) found.push({ on, node, path, deep: 0, ...more }); };
  // The programs whose name `wanted` takes, `most` folders down. What stands beside one in its folder may describe it.
  const walk = async (on, folder, path, wanted, most = DEEP, deep = 0) => {
    const inside = await folder.children();
    const meta = inside.find((node) => !node.folder && lower(node) === "meta.xml");
    for (const node of inside) {
      if (!seen(node)) continue;
      if (!node.folder) { if (wanted.test(node.name)) add(on, node, path + node.name, { deep, meta, home: folder.name }); }
      else if (deep < most) await walk(on, node, `${path}${node.name}/`, wanted, most, deep + 1);
    }
  };
  const modules = async (contents, path) => {
    whole = true;
    for (const title of await contents.children()) {
      if (!title.folder || !MODULE.test(title.name)) continue;
      const main = (await title.children()).find((node) => !node.folder && lower(node) === "exefs.nsp");
      if (main) add("switch", main, `${path}${title.name}/${main.name}`, { module: title.name.toUpperCase() });
    }
  };
  // The titles a 3DS installed. What is in their folders is encrypted, games included, and is not opened: a folder's name is enough.
  const titles = async (top) => {
    const under = async (folder) => (await folder.children()).filter((one) => one.folder);
    for (const system of (await under(top)).filter((one) => HIDDEN.test(one.name))) {
      for (const card of (await under(system)).filter((one) => HIDDEN.test(one.name))) {
        const kept = named(await under(card), "title");
        const apps = kept && named(await under(kept), "00040000");
        for (const one of apps ? await under(apps) : []) if (LOW.test(one.name)) add("n3ds", null, "", { module: `00040000${one.name.toUpperCase()}` });
      }
    }
  };
  const games = async (folder, path) => {
    for (const app of await folder.children()) {
      if (!app.folder || !seen(app) || BOUGHT.test(app.name)) continue;
      const inside = await app.children();
      const main = inside.find((node) => !node.folder && lower(node) === "eboot.pbp");
      if (main) { add("psp", main, `${path}${app.name}/${main.name}`, { home: app.name }); continue; }
      // Some sort them in folders of their own.
      for (const one of inside) {
        const other = one.folder && !BOUGHT.test(one.name) && (await one.children()).find((node) => !node.folder && lower(node) === "eboot.pbp");
        if (other) add("psp", other, `${path}${app.name}/${one.name}/${other.name}`, { deep: 1, home: one.name });
      }
    }
  };

  // What each folder at a card's root holds, by its name.
  const PLACES = {
    switch: (node, path) => walk("switch", node, path, PROGRAM),
    atmosphere: async (node, path) => {
      const contents = named(await node.children(), "contents");
      if (contents) await modules(contents, `${path}${contents.name}/`);
    },
    "3ds": (node, path) => walk("n3ds", node, path, /\.3dsx$/i),
    luma: (node, path) => walk("n3ds", node, path, /\.(3gx|firm)$/i),
    "nintendo 3ds": (node) => titles(node),
    wiiu: (node, path) => walk("wiiu", node, path, /\.(wuhb|rpx|wps|wms|elf)$/i, 5),
    apps: (node, path) => walk("wii", node, path, /^boot\.(dol|elf)$/i, 1),
    psp: async (node, path) => {
      for (const one of await node.children()) if (one.folder && /^game\d*$/i.test(one.name)) await games(one, `${path}${one.name}/`);
    },
    seplugins: (node, path) => walk("psp", node, path, /\.prx$/i, 2),
  };
  // At its root too, a Switch and a 3DS open a program.
  const ROOT = [["switch", PROGRAM], ["n3ds", /^boot\.firm$|\.3dsx$/i]];
  const card = async (nodes, path = "") => {
    const places = nodes.filter((node) => node.folder && Object.hasOwn(PLACES, lower(node)));
    if (!places.length) return false;
    for (const node of nodes) {
      const on = !node.folder && seen(node) && ROOT.find(([, wanted]) => wanted.test(node.name));
      if (on) add(on[0], node, path + node.name);
    }
    for (const node of places) await PLACES[lower(node)](node, `${path}${node.name}/`);
    return true;
  };
  const alone = (name) => ALONE.find(([, wanted]) => wanted.test(name))?.[0];

  // A copy of a card may be in a folder that has the name of one of its own: psp/PSP/GAME.
  const only = picked.length === 1 && picked[0].folder ? await picked[0].children() : [];
  if (named(only, picked[0] && lower(picked[0])) ? await card(only) : await card(picked)) return { found, whole };
  const meta = picked.filter((node) => !node.folder && lower(node) === "meta.xml")[0];
  for (const node of picked) {
    const path = `${node.name}/`;
    if (!node.folder) { if (alone(node.name) && seen(node)) add(alone(node.name), node, node.name, { meta }); continue; }
    const inside = await node.children();
    if (await card(inside)) continue;
    if (named(inside, "contents")) { await PLACES.atmosphere(node, path); continue; }
    if (lower(node) === "contents" && inside.some((one) => one.folder && MODULE.test(one.name))) { await modules(node, path); continue; }
    if (/^game\d*$/i.test(node.name)) { await games(node, path); continue; }
    // A copy of the card in a folder of this one; failing that, a folder of programs.
    let copy = false;
    for (const one of inside.filter((other) => other.folder && !other.name.startsWith(".")).slice(0, 60)) {
      if (copy || inside.some((other) => !other.folder && alone(other.name))) break;
      copy = await card(await one.children(), `${one.name}/`);
    }
    if (!copy) for (const [on, wanted] of ALONE) await walk(on, node, path, wanted);
  }
  return { found, whole };
}

// ---- What a Switch program says of itself: the same reading as tools/programs.py and tools/content.py, a piece at a time.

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

async function readSwitch(file, none) {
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

// ---- What a program of the other consoles says of itself: the same reading as tools/cards.py.

const POWERPC = [0x7f, 0x45, 0x4c, 0x46, 1, 2, 1];       // how an ELF of the Wii and the Wii U begins
const tidy = (text) => [...(text ?? "").replace(/[\p{Cc}\s]+/gu, " ").trim()].slice(0, 128).join("");
const says = (name, author, version) => (tidy(name) ? { name: tidy(name), author: tidy(author), version: tidy(version) } : {});
const starts = (view, bytes) => view.byteLength >= bytes.length && bytes.every((one, at) => view.getUint8(at) === one);
const high = (view, at) => (at >= 0 && at + 4 <= view.byteLength ? view.getUint32(at) : 0);         // the highest byte first
const higher = (view, at) => high(view, at) * 2 ** 32 + high(view, at + 4);
const bytes = (view) => new Uint8Array(view.buffer, view.byteOffset, view.byteLength);
const plainly = (view) => new TextDecoder().decode(bytes(view));

const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" };
const letters = (text) => text.replace(/&(?:#(\d{1,7})|#x([0-9a-f]{1,6})|(\w+));/gi, (all_, ten, hex, name) => {
  const code = ten ? Number(ten) : hex ? parseInt(hex, 16) : 0;
  return code ? (code <= 0x10ffff ? String.fromCodePoint(code) : "") : ENTITIES[name?.toLowerCase()] ?? all_;
});
async function beside(meta) {
  if (!meta) return {};
  const file = await meta.file();
  const text = (await file.slice(0, 0x10000).text()).replace(/<!--[^]*?-->/g, "");
  const field = (name) => letters(new RegExp(`<${name}>([^<]*)</${name}>`, "i").exec(text)?.[1] ?? "");
  return says(field("name"), field("coder") || field("author"), field("version"));
}

// Where `name` is in a table of bytes; -1: nowhere.
const where = (view, name) => {
  const held = bytes(view);
  const wanted = new TextEncoder().encode(name);
  for (let at = held.indexOf(wanted[0]); at >= 0; at = held.indexOf(wanted[0], at + 1)) if (wanted.every((one, step) => held[at + step] === one)) return at;
  return -1;
};
const TABLE = 1024 * 1024;      // the most a table of names is read of
async function bundle(file, head) {
  const names = await piece(file, higher(head, 0x38), Math.min(higher(head, 0x40), TABLE));
  const at = where(names, "meta.ini") - 32;
  if (at < 0) return {};
  const text = plainly(await piece(file, higher(head, 0x48) + higher(names, at + 8), Math.min(higher(names, at + 16), 4096)));
  const field = (name) => new RegExp(`^${name}[^\\S\\n]*=(.*)$`, "im").exec(text)?.[1] ?? "";
  return says(field("longname").trim() || field("shortname"), field("author"), "");
}

// A part of a Wii U program, often kept small. A browser that cannot open it says nothing of it.
const opened = async (view, small) => {
  if (!small) return view;
  if (!("DecompressionStream" in globalThis)) return new DataView(new ArrayBuffer(0));
  const stream = new Blob([bytes(view).subarray(4)]).stream().pipeThrough(new DecompressionStream("deflate"));
  return new DataView(await new Response(stream).arrayBuffer());
};
async function noted(file, head) {
  const [size, count, last] = [head.getUint16(46), head.getUint16(48), head.getUint16(50)];
  if (size < 40 || count > 200) return {};
  const table = await piece(file, high(head, 32), size * count);
  const part = async (at) => {
    if (high(table, at + 20) > TABLE) return new DataView(new ArrayBuffer(0));
    return opened(await piece(file, high(table, at + 16), high(table, at + 20)), high(table, at + 8) & 0x08000000);
  };
  const names = await part(size * last);
  for (let one = 0; one < count; one += 1) {
    if (one === last || !/^\.wu[pm]s\.meta$/.test(written(names, high(table, size * one), Math.min(11, names.byteLength - high(table, size * one))))) continue;
    const fields = new Map(plainly(await part(size * one)).split("\0").filter((line) => line.includes("=")).map((line) => [line.slice(0, line.indexOf("=")), line.slice(line.indexOf("=") + 1)]));
    return says(fields.get("name") || fields.get("export_name") || fields.get("module_name"), fields.get("author"), fields.get("version"));
  }
  return {};
}

const smdh = (view) => {
  if (magic(view, 0) !== "SMDH" || view.byteLength < 0x2008) return {};
  const text = (at, size) => new TextDecoder("utf-16le").decode(new Uint8Array(view.buffer, view.byteOffset + at, size)).split("\0")[0];
  for (const language of [1, ...Array(16).keys()]) {
    const found = says(text(8 + 0x200 * language, 0x80), text(8 + 0x200 * language + 0x180, 0x80), "");
    if (found.name) return found;
  }
  return {};
};

const sfo = (view) => {
  const found = new Map();
  if (high(view, 0) !== 0x00505346) return found;
  const [keys, values, count] = [word(view, 8), word(view, 12), word(view, 16)];
  const text = (at, size) => (at < view.byteLength ? written(view, at, Math.min(size, view.byteLength - at)) : "");
  for (let at = 20; at < 20 + 16 * Math.min(count, 64) && at + 16 <= view.byteLength; at += 16) {
    if (view.getUint16(at + 2, true) === 0x0204) found.set(text(keys + view.getUint16(at, true), 32), text(values + word(view, at + 12), word(view, at + 4)));
  }
  return found;
};

const LARGE = 512 * 1024;       // the most an image of what a program says of itself takes
const READ = {
  switch: readSwitch,
  n3ds: async (file, none) => {
    const head = await piece(file, 0, 0x40);
    const kind = { "3DSX": "3dsx", "3GX$": "3gx", FIRM: "firm" }[magic(head, 0)];
    if (!kind) return { ...none, broken: true };
    if (kind === "3dsx" && head.getUint16(4, true) >= 0x2c) return { ...none, kind, ...smdh(await piece(file, word(head, 0x20), 0x36c0)) };
    if (kind !== "3gx") return { ...none, kind };
    const text = async (at) => plainly(await piece(file, word(head, at + 4), Math.min(word(head, at), 512))).split("\0")[0];
    const version = word(head, 8);
    return { ...none, kind, ...says(await text(0x18), await text(0x10), version ? [24, 16, 8].map((shift) => (version >>> shift) & 255).join(".") : "") };
  },
  wiiu: async (file, none, { meta }) => {
    const head = await piece(file, 0, 0x50);
    if (magic(head, 0) === "WUHB" && head.byteLength === 0x50) return { ...none, kind: "wuhb", ...await bundle(file, head) };
    if (!starts(head, POWERPC) || head.byteLength < 52) return { ...none, broken: true };
    const own = head.getUint16(16) === 0xfe01 ? await noted(file, head).catch(() => ({})) : {};
    return { ...none, kind: own.name ? (/\.wms$/i.test(file.name) ? "wms" : "wps") : head.getUint16(16) === 0xfe01 ? "rpx" : "hbl", ...(own.name ? own : await beside(meta)) };
  },
  // A dol has no mark of its own: its folder says what it is.
  wii: async (file, none, { meta }) => ({ ...none, kind: "dol", ...await beside(meta) }),
  psp: async (file, none) => {
    const head = await piece(file, 0, 0x40);
    if (high(head, 0) === 0x00504250) {
      const about = sfo(await piece(file, word(head, 8), Math.min(Math.max(0, word(head, 12) - word(head, 8)), LARGE)));
      // A game bought says so: it is left there, and nothing is said of it. The version is the tools' own, 1.00, not the author's.
      return about.get("CATEGORY") === "MG" ? { ...none, kind: "pbp", ...says(about.get("TITLE"), "", "") } : { ...none, bought: true };
    }
    if (magic(head, 0) === "~PSP") return { ...none, kind: "prx", ...says(written(head, 0x0a, 28), "", "") };
    if (magic(head, 0) !== "\x7fELF") return { ...none, broken: true };
    const first = await piece(file, word(head, 28), 16);
    return { ...none, kind: "prx", ...says(written(await piece(file, (word(first, 12) & 0x7fffffff) + 4, 28), 0, 28), "", "") };
  },
};
// `more`: the console it is for (`on`), and the meta.xml of its folder.
export const read = (file, more = { on: "switch" }) => READ[more.on](file, { name: "", author: "", version: "", size: file.size, mark: "unknown", second: null }, more);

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
  // A day and a number do not count the same thing.
  const [day, other_] = [a, b].map((found) => found.length > 1 && found[0] >= 2000 && found[0] < 2100);
  if (day !== other_) return null;
  for (let at = 0; at < Math.max(a.length, b.length); at += 1) if ((a[at] ?? 0) !== (b[at] ?? 0)) return (a[at] ?? 0) < (b[at] ?? 0) ? -1 : 1;
  return 0;
};

// ---- Which homebrew of Bivouac a program is (known.json, made by tools/card_page.py).

const plain = (text) => text.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const stem = (name) => plain(name.replace(/\.\w+$/, "").replace(/[-_ ]?v?\d+(\.\d+)+.*$/i, ""));

// A program is of Bivouac's when it has its number, or by what it says of itself. `kind`: the consoles that have several say which.
export const prepare = ({ apps }) => apps.flatMap((app) => app.programs.map(([file, name, author, version, size, digest, follows, kind = "", title = ""], at) => ({
  id: app.id, on: app.on, key: `${app.id}@${app.on}`, at, module: title || (MODULE.test(file) ? file : ""), said: Boolean(title) || !MODULE.test(file),
  file: stem(file), name: plain(name), author: own(author), version, size, digest, follows, kind, count: app.programs.length, from: app.of ?? [],
})));
// What a tool writes when nobody does is no author.
const own = (author) => (/^(built with|unspecified|your name|you$|author$)/i.test(author) ? "" : plain(author));
const family = (console_) => (console_ === "switch2" ? "switch" : console_);

const alike = (mine, entry) => {
  const near = mine.name && entry.name && mine.name.length > 3 && entry.name.length > 3 && (mine.name.startsWith(entry.name) || entry.name.startsWith(mine.name));
  return (mine.name && mine.name === entry.name ? 3 : near ? 1 : 0) + (mine.author && mine.author === entry.author ? 2 : 0) + (mine.file && mine.file === entry.file ? 2 : 0);
};

async function recognise(program, file, entries) {
  const pool = entries.filter((entry) => family(entry.on) === program.on && (program.module ? entry.module === program.module : entry.said));
  const sized = file ? pool.filter((entry) => entry.digest && entry.size === program.size) : [];
  let digest = "";
  if (sized.length && program.size <= LARGEST) digest = await fingerprint(file);
  let hits = sized.filter((entry) => digest.startsWith(entry.digest));
  const same = hits.length > 0;
  let how = same ? "its SHA-256: the author's own file" : "";
  if (!same && program.module) { hits = pool; how = "its number"; }
  else if (!same) {
    // Every program of a Wii, and every app of a PSP, has the same name: its folder's tells it apart.
    const name = program.path.split("/").at(-1);
    const mine = { name: plain(program.name), author: own(program.author), file: stem(/^(boot\.(dol|elf)|eboot\.pbp)$/i.test(name) ? `${program.home ?? ""}.` : name) };
    const scores = pool.map((entry) => alike(mine, entry));
    const best = Math.max(0, ...scores);
    // A file's name alone is enough only when the program says no other.
    if (best >= (mine.name ? 3 : 2)) {
      hits = pool.filter((_, at) => scores[at] === best);
      const [{ name: theirs, author, file: called }] = hits;
      how = [mine.name && (mine.name === theirs ? "the name it gives itself" : theirs && "the start of its name"), mine.author && mine.author === author && "its author", mine.file && mine.file === called && "its file's name"].filter(Boolean).join(", ");
    }
  }
  const console_ = program.second ? "switch2" : "switch";
  if (hits.some((entry) => entry.on === console_)) hits = hits.filter((entry) => entry.on === console_);
  return { hits, same, how, digest };
}

const judge = (program, entry, same) => {
  if (same) return "same";
  const differs = Boolean(entry.digest);
  const order = entry.version && program.version ? compare(program.version, entry.version) : null;
  if (order) return order < 0 ? "late" : "newer";
  // The same number, on another file: believed when the author's numbers follow the releases.
  if (order === 0 && (entry.follows || !differs)) return entry.follows ? "same" : "unsure";
  // Elsewhere than on a Switch, an author often publishes the same version as several files: another file proves nothing.
  return differs && program.on === "switch" ? "other" : "unsure";
};

const BEST = ["newer", "same", "late", "other", "unsure"];
const sum = (states) => ["late", "other"].find((one) => states.includes(one)) ?? (states.includes("newer") ? "newer" : states.includes("same") ? "same" : "unsure");

// Several homebrews can ship the same program. What tells them apart, in turn; `sure`: those that something else on the card shows.
const homes = (hits) => new Set(hits.map((hit) => hit.id));
const narrow = (program, sure = null) => {
  let { hits } = program;
  let why = "";
  const keep = (some, reason) => { if (some.length && homes(some).size < homes(hits).size) { hits = some; why = reason; } };
  if (homes(hits).size > 1 && !program.module) {
    // The one that is that program alone: the others carry it along with theirs.
    keep(hits.filter((hit) => hit.count === 1), "it is that homebrew's only program");
    if (!program.same) {
      const orders = hits.map((hit) => (program.version && hit.version ? compare(program.version, hit.version) : null));
      if (orders.includes(0)) keep(hits.filter((_, at) => orders[at] === 0), "its version");
      else if (orders.includes(-1)) keep(hits.filter((_, at) => orders[at] !== 1), "its version, later than the others' latest");
    }
  }
  if (sure && homes(hits).size > 1) keep(hits.filter((hit) => sure.has(hit.id)), "the rest of that homebrew is there");
  let maybe = [];
  if (sure && homes(hits).size > 1) {
    const all = [...homes(hits)];
    const first = all.filter((id) => hits.every((hit) => hit.id === id || hit.from.includes(id)));
    if (first.length === 1) { maybe = all.filter((id) => id !== first[0]); keep(hits.filter((hit) => hit.id === first[0]), "nothing tells them apart: the one the others come from"); }
  }
  return { hits, maybe, why };
};

// The folder a program is in, below its console's own: switch/lantern/.
const within = (one) => (one.deep && !/^\.|^$/.test(one.path.split("/")[1] ?? "") ? one.path.split("/").slice(0, 2).join("/") : "");

// The whole reading. `known`: known.json; `told(done, total)` as it goes.
export async function look(picked, known, told = () => {}) {
  const entries = prepare(known);
  const { found, whole } = await programs(picked);
  const read_ = [];
  let [done, broken, bought, games, refused] = [0, 0, 0, 0, 0];
  const log = [];
  const facts = ({ on, path, module, kind, size, name, author, version, mark, digest }) => ({ on, path: path || (module && `installed title ${module}`), module: path && module, kind, size, name, author, version, mark, digest });
  told(0, found.length);
  for (const { node, ...where } of found) {
    try {
      const file = node && await node.file();
      const program = { ...where, ...(file ? await read(file, where) : { name: "", author: "", version: "", mark: "unknown", second: null }) };
      if (program.broken) { broken += 1; if (REFUSED.test(program.path)) refused += 1; else log.push({ ...facts(program), left: "not a program, or damaged" }); }
      else if (program.bought) bought += 1;
      else read_.push({ ...program, ...await recognise(program, file, entries) });
    } catch (error) {           // Unplugged, or damaged: the others are read all the same.
      broken += 1;
      if (REFUSED.test(where.path)) refused += 1;
      else log.push({ ...facts(where), left: `not read: ${error.name}: ${error.message}` });
    }
    finally { told(done += 1, found.length); }
  }

  // Several homebrews can share a background program's number: the one whose other files are there.
  const sure = new Set(read_.map((one) => narrow(one).hits).filter((hits) => homes(hits).size === 1).map(([hit]) => hit.id));
  // The programs that stand first in a folder: what is deeper there is a part of theirs.
  const first = new Map(read_.filter((one) => one.deep === 1 && within(one)).map((one) => [within(one), one]));
  const homebrews = new Map();
  const [either, others] = [[], []];
  let skipped = 0;
  for (const one of read_) {
    const { hits, maybe, why } = narrow(one, sure);
    const ids = [...homes(hits)];
    const told_ = (left) => log.push({ ...facts(one), found: ids, how: one.how, why, maybe, ...left });
    const owner = one.on === "switch" && one.deep > 1 && first.get(within(one));
    if (owner && !ids.some((id) => homes(owner.hits).has(id))) told_({ found: [], left: `a part of ${within(one)}/` });
    else if (!ids.length) {
      if (one.module && one.on === "n3ds") { games += 1; continue; }       // Most are games: nothing is said of them.
      const name = one.name || (one.home && /^(boot|eboot)\./i.test(one.path.split("/").at(-1)) ? one.home : one.path.split("/").at(-1));
      if (REFUSED.test(`${one.path} ${one.name}`)) { skipped += 1; refused += 1; }
      // Aroma's own modules, and the system's update for a PSP, are nobody's homebrew.
      else if (one.module || one.kind === "wms" || one.kind === "firm" || /^update$/i.test(one.home ?? "")) { skipped += 1; told_({ left: "a part of the system, or a number Bivouac does not know" }); }
      else if (one.deep <= (one.on === "wiiu" ? 5 : 1)) { others.push({ name, version: one.version, path: one.path, risk: one.mark === "old" }); told_({ left: "not in Bivouac" }); }
      else told_({ left: "not in Bivouac, and too deep to be a homebrew of its own" });
    } else if (ids.length > 1) { either.push({ ids, on: hits[0].on, path: one.path, risk: one.mark === "old" }); told_({ left: "one of these: nothing tells which" }); }
    else {
      const [hit] = hits;
      const state = judge(one, hit, one.same);
      if (!homebrews.has(hit.key)) homebrews.set(hit.key, { key: hit.key, id: hit.id, on: hit.on, maybe, files: [] });
      const app = homebrews.get(hit.key);
      app.maybe = app.maybe.filter((id) => maybe.includes(id));
      app.files.push({ at: hit.at, path: one.path, version: one.version, follows: hit.follows, mark: one.mark, state });
      told_({ state, latest: [hit.version, hit.size, hit.digest, hit.follows] });
    }
  }
  // Whose card it is: the consoles whose programs are there.
  const consoles = [...new Set(read_.map((one) => (one.on === "switch" ? one.hits[0]?.on ?? (one.second ? "switch2" : "switch") : one.on)))];
  return {
    log: { lines: log.sort((a, b) => (a.path < b.path ? -1 : 1)), bought, games, refused }, whole, consoles, read: read_.length, broken, skipped, either, others: others.sort((a, b) => a.name.localeCompare(b.name)),
    homebrews: [...homebrews.values()].map(({ files, ...app }) => {
      const each = Map.groupBy ? Map.groupBy(files, (one) => one.at) : files.reduce((all, one) => all.set(one.at, [...(all.get(one.at) ?? []), one]), new Map());
      const best = [...each.values()].map((copies) => [...copies].sort((a, b) => BEST.indexOf(a.state) - BEST.indexOf(b.state))[0]);
      const state = sum(best.map((one) => one.state));
      // A tool that comes along has a version of its own: when all is up to date, it does not speak for the homebrew.
      const main = best.find((one) => one.state === state && one.version && one.follows)
        ?? (state === "same" ? [...best].sort((a, b) => a.at - b.at)[0] : best.find((one) => one.state === state && one.version) ?? best.find((one) => one.version));
      // Some menus put a copy of themselves at the card's root, where the console starts it.
      const twice = [...each.values()].filter((copies) => copies.length > 1 && !(copies.some((one) => one.path === "hbmenu.nro") && new Set(copies.map((one) => `${one.state} ${one.version}`)).size === 1));
      return { ...app, state, version: main?.version ?? "", risk: best.some((one) => one.mark === "old"),
        // First the one whose version is told.
        paths: [...files].sort((a, b) => Number(b === main) - Number(a === main)).map((one) => one.path).filter(Boolean),
        twice: twice.flatMap((copies) => copies.map(({ path, version }) => ({ path, version }))) };
    }),
  };
}

// ---- What was read and why, for who wants to look into it. It is text on the visitor's screen: they alone can save or share it.
// What Bivouac does not speak of, and the games, are counted there too, and never named.
export const journal = (result, { catalogue = "", browser = "", date = "", how = "", error = "" } = {}) => {
  const lines = ["Bivouac: what was read on a memory card", "Made in the browser, sent nowhere. Look at it before you share it: it has the paths of your homebrews.", "",
    `Read on: ${date}`, `Catalogue of: ${catalogue}`, `Browser: ${browser}`, `Opened as: ${how}`];
  if (error) lines.push(`Stopped by: ${error}`);
  if (!result) return `${lines.join("\n")}\n`;
  const { log, consoles, read: count, broken, skipped, homebrews, either, others } = result;
  lines.push(`Console: ${consoles.join(", ") || "unknown"}`,
    `Programs read: ${count}. Homebrews: ${homebrews.length}. One of several: ${either.length}. Not in Bivouac: ${others.length}. Left aside: ${skipped}. Unreadable: ${broken}. Never named, for docs/rules.md: ${log.refused}.`);
  if (log.games) lines.push(`Installed titles Bivouac does not know, games among them: ${log.games}.`);
  if (log.bought) lines.push(`Games bought: ${log.bought}.`);
  for (const one of log.lines) {
    const says_ = [one.name && `"${one.name}"`, one.author && `by ${one.author}`, one.version && `version ${one.version}`].filter(Boolean).join(" ");
    const is = [one.on, one.kind, one.size !== undefined && `${one.size} bytes`, one.mark && one.mark !== "unknown" && `libnx: ${one.mark}`, one.digest && `SHA-256 ${one.digest}`].filter(Boolean).join(", ");
    lines.push("", one.path, `  is: ${is}`, `  says: ${says_ || "nothing"}`);
    if (one.found?.length) lines.push(`  found: ${one.found.join(", ")}, by ${one.how}${one.why ? `; chosen for: ${one.why}` : ""}${one.maybe?.length ? ` (${one.maybe.join(", ")})` : ""}`);
    if (one.latest) {
      const [version, size, digest, follows] = one.latest;
      lines.push(`  latest: ${[version ? `says version ${version}${follows ? "" : ", which is not the release's"}` : "says no version", size && `${size} bytes`, digest && `SHA-256 ${digest}…`].filter(Boolean).join(", ")}`, `  result: ${one.state}`);
    }
    if (one.left) lines.push(`  result: ${one.left}`);
  }
  return `${lines.join("\n")}\n`;
};
