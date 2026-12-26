// Says what a file is by its first bytes, as tools/ do for the catalogue, then by its ending (formats.js shows it). The
// names it gives are the anchors of tools/formats_page.py. It has no way to send anything, and nothing of the page is
// here, so tests/test_formats.py runs it with Node.js.

const TAIL = 65557;             // where a ZIP's own list can be: its last record, and the longest comment after it
const LIST = 4 * 1024 * 1024;   // of a ZIP's list, what is read at most
const DISC = 0x10000;           // where an Xbox disc says what it is
const DISC_SAYS = "MICROSOFT*XBOX*MEDIA";

export const endingOf = (name) => /\.([a-z0-9]+)$/i.exec(name.trim())?.[1].toLowerCase() ?? "";

// What an ending alone can be. A few are on several devices.
const ENDINGS = {
  kip1: ["kip"], dsi: ["nds"], dol: ["dol", "cube"], gci: ["gci"], gcm: ["iso-gc"], elf: ["elf", "elf-wiiu", "elf-360", "ee"], bin: ["bin", "bin-ps4", "flash"], pkg: ["pkg", "pkg-ps4"], prx: ["prx", "prx-ps4"], xex: ["xex", "xex-plugin"],
  tik: ["wup"], tmd: ["wup"], appx: ["msix"], msixbundle: ["msix"], appxbundle: ["msix"], "7z": ["zip"], rar: ["zip"], con: ["stfs"], live: ["stfs"],
};
const ALONE = new Set(["nro", "ovl", "nsp", "kip", "cia", "3dsx", "3gx", "firm", "nds", "wuhb", "rpx", "wps", "wms", "dol", "wad", "self", "sprx", "pbp", "vpk", "suprx", "skprx", "msix", "xbe", "iso", "ipk", "wgt", "tpk", "zip"]);
export const byEnding = (ending) => ENDINGS[ending] ?? (ALONE.has(ending) ? [ending] : []);

const letters = (bytes, from, size) => String.fromCharCode(...bytes.subarray(from, from + size));

const elf = (view, ending) => {
  const wide = view.getUint8(4) === 2, small = view.getUint8(5) === 1;
  const type = view.getUint16(16, small), machine = view.getUint16(18, small);
  if (!small) {
    if (type === 0xfe01) return [["wps", "wms"].includes(ending) ? ending : "rpx"];
    return machine === 21 || wide ? ["elf-360"] : machine === 20 ? ["elf-wiiu"] : [];
  }
  if (machine === 62) return [ending === "prx" ? "prx-ps4" : "elf"];
  return machine === 8 ? [type === 2 && ending !== "prx" ? "ee" : "prx"] : [];     // a program of the PlayStation 2, a module of the PSP
};

/** What the first bytes say: names, or null when they say nothing. */
export const byBytes = (bytes, ending) => {
  if (bytes.length < 4) return null;
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const four = letters(bytes, 0, 4), number = view.getUint32(0);
  const has = (size) => bytes.length >= size;
  if (letters(bytes, 16, 4) === "NRO0") return [ending === "ovl" ? "ovl" : "nro"];
  const plain = { PFS0: "nsp", KIP1: "kip", "3DSX": "3dsx", "3GX$": "3gx", FIRM: "firm", WUHB: "wuhb", XBEH: "xbe", "CON ": "stfs", LIVE: "stfs", PIRS: "stfs", "\0PBP": "pbp", "~PSP": "prx" }[four];
  if (plain) return [plain];
  if (has(0x20) && view.getUint32(0x1c) === 0xc2339f3d) return ["iso-gc"];     // what every GameCube disc says
  if (number === 0x20200000 && has(0x2020)) return ["cia"];
  if (four === "\x7fELF" && has(20)) return elf(view, ending);
  if (number === 0x4f153d1d || number === 0x5414f5ee) return [ending === "prx" || ending === "sprx" ? "prx-ps4" : "elf"];
  if (four === "\x7fPKG" && has(8)) return view.getUint16(6) === 1 ? ["pkg"] : [];
  if (four === "\x7fCNT" || four === "\x7fFIH") return ["pkg-ps4"];
  // Signed for the PlayStation 3, its version is written the other way round than for the Vita.
  if (four === "SCE\0" && has(8)) return view.getUint32(4) === 2 ? [ending === "sprx" ? "sprx" : "self"] : ["suprx", "skprx"].includes(ending) ? [ending] : [];
  if (four === "XEX2" && has(8)) return [view.getUint32(4) & 8 ? "xex-plugin" : "xex"];
  if (has(8) && number === 0x20 && [0x4973, 0x6962].includes(view.getUint16(4))) return ["wad"];
  if (has(0x15e) && view.getUint16(0x15c) === 0x56cf) return ["nds"];
  if (letters(bytes, 0, 8) === "!<arch>\n" && ending === "ipk") return ["ipk"];
  if (four === "PK\x03\x04") return ["vpk", "wgt", "tpk", "msix"].includes(byEnding(ending)[0]) ? byEnding(ending) : ["zip"];
  if (four === "Rar!" || number === 0x377abcaf) return ["zip"];
  return null;
};

/** The names of what is in a ZIP, from its list at the end; none when the list cannot be read. */
export const listed = async (size, read) => {
  const from = Math.max(0, size - TAIL), tail = await read(from, size);
  let at = tail.length - 22;
  while (at >= 0 && !(tail[at] === 0x50 && tail[at + 1] === 0x4b && tail[at + 2] === 5 && tail[at + 3] === 6)) at -= 1;
  if (at < 0) return [];
  const end = new DataView(tail.buffer, tail.byteOffset + at, 22), many = end.getUint32(12, true), start = end.getUint32(16, true);
  if (start + many > size) return [];
  const bytes = await read(start, start + Math.min(many, LIST)), view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), names = [];
  for (let here = 0; here + 46 <= bytes.length && view.getUint32(here) === 0x504b0102;) {
    const name = view.getUint16(here + 28, true);
    names.push(new TextDecoder().decode(bytes.subarray(here + 46, here + 46 + name)));
    here += 46 + name + view.getUint16(here + 30, true) + view.getUint16(here + 32, true);
  }
  return names;
};

// What an archive's files are, by their names: the endings that are of one device only, and the folder of a PS5 homebrew.
const inside = (names) => {
  const lower = names.map((name) => name.toLowerCase().replaceAll("\\", "/"));
  const found = new Set();
  if (lower.some((name) => /(^|\/)eboot\.bin$/.test(name)) && lower.some((name) => /(^|\/)sce_sys\//.test(name))) found.add("folder");
  if (lower.some((name) => /(^|\/)title\.tik$/.test(name))) found.add("wup");
  for (const name of lower) {
    const kinds = byEnding(endingOf(name));
    if (kinds.length === 1 && kinds[0] !== "zip") found.add(kinds[0]);
  }
  return [...found];
};

/** {found, inside}: the names of what a file can be, and of what its archive holds. `read(from, to)` gives its bytes. */
export const recognise = async ({ name, size, read }) => {
  const ending = endingOf(name), by = byEnding(ending);
  const said = byBytes(await read(0, Math.min(size, 0x2020)), ending);
  if (said?.[0] === "zip") return { found: said, inside: by[0] === "zip" && ending !== "zip" ? [] : inside(await listed(size, read)) };
  if (said) return { found: said, inside: [] };
  if (ending === "iso") {
    const disc = size > DISC + 20 && new TextDecoder("latin1").decode(await read(DISC, DISC + 20)) === DISC_SAYS;
    if (disc) return { found: ["iso"], inside: [] };
    const plain = size > 0x8006 && new TextDecoder("latin1").decode(await read(0x8000, 0x8006)) === "\x01CD001";     // an ordinary disc: a PlayStation 2 one
    return { found: plain ? ["iso-ps2"] : [], inside: [] };
  }
  return { found: by, inside: [] };
};
