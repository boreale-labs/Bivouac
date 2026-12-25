// A QR code drawn in the browser (ISO/IEC 18004), so that a camp's link is given to nobody: bytes, versions 1 to 25,
// the better of the two corrections L and M that keeps the code as small. With nothing of the page, so that the tests
// run it (tests/test_camp.py).
const EACH = {                 // the correction's bytes in a block, by version
  L: [7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26],
  M: [10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28],
};
const BLOCKS = {               // and how many blocks
  L: [1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12],
  M: [1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21],
};
const LEVEL = { L: 1, M: 0 };  // as the format's bits write it
const LAST = EACH.L.length;

// Where the small squares are, on both axes.
const places = (version) => {
  if (version === 1) return [];
  const many = Math.floor(version / 7) + 2;
  const step = Math.floor((version * 8 + many * 3 + 5) / (many * 4 - 4)) * 2;
  return [6, ...Array.from({ length: many - 1 }, (_, at) => version * 4 + 10 - step * at).reverse()];
};
const bytesIn = (version) => {
  let bits = (16 * version + 128) * version + 64;
  if (version > 1) { const many = Math.floor(version / 7) + 2; bits -= (25 * many - 10) * many - 55; }
  if (version > 6) bits -= 36;
  return bits >> 3;
};
const room = (version, level) => bytesIn(version) - EACH[level][version - 1] * BLOCKS[level][version - 1];
const head = (version) => (version < 10 ? 12 : 20);

const times = (a, b) => {
  let made = 0;
  for (let bit = 7; bit >= 0; bit -= 1) made = (made << 1) ^ ((made >> 7) * 0x11d) ^ (((b >> bit) & 1) * a);
  return made;
};
const divisor = (degree) => {
  const made = new Uint8Array(degree);
  made[degree - 1] = 1;
  for (let at = 0, root = 1; at < degree; at += 1, root = times(root, 2)) {
    for (let one = 0; one < degree; one += 1) made[one] = times(made[one], root) ^ (made[one + 1] ?? 0);
  }
  return made;
};
const correction = (data, by) => {
  const left = new Uint8Array(by.length);
  for (const byte of data) {
    const factor = byte ^ left[0];
    left.copyWithin(0, 1);
    left[by.length - 1] = 0;
    for (let at = 0; at < by.length; at += 1) left[at] ^= times(by[at], factor);
  }
  return left;
};

const words = (bytes, version, level) => {
  const all = room(version, level);
  const bits = [];
  const push = (value, length) => { for (let bit = length - 1; bit >= 0; bit -= 1) bits.push((value >> bit) & 1); };
  push(4, 4);
  push(bytes.length, head(version) - 4);
  for (const byte of bytes) push(byte, 8);
  push(0, Math.min(4, all * 8 - bits.length));
  while (bits.length % 8) bits.push(0);
  const data = Uint8Array.from({ length: all }, (_, at) => (at * 8 < bits.length ? bits.slice(at * 8, at * 8 + 8).reduce((sum, bit) => sum * 2 + bit, 0) : (at - bits.length / 8) % 2 ? 0x11 : 0xec));

  const [each, many] = [EACH[level][version - 1], BLOCKS[level][version - 1]];
  const long = all % many;                       // the last blocks have one byte more
  const by = divisor(each);
  const blocks = [];
  for (let at = 0, from = 0; at < many; at += 1) {
    const size = Math.floor(all / many) + Number(at >= many - long);
    blocks.push(data.slice(from, from += size));
  }
  const checks = blocks.map((block) => correction(block, by));
  const made = [];
  for (let at = 0; at < blocks.at(-1).length; at += 1) for (const block of blocks) if (at < block.length) made.push(block[at]);
  for (let at = 0; at < each; at += 1) for (const check of checks) made.push(check[at]);
  return made;
};

const MASKS = [(x, y) => (x + y) % 2, (_, y) => y % 2, (x) => x % 3, (x, y) => (x + y) % 3, (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2,
  (x, y) => ((x * y) % 2) + ((x * y) % 3), (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2, (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2];

const empty = (version, level) => {
  const side = version * 4 + 17;
  const dark = Array.from({ length: side }, () => new Uint8Array(side));
  const fixed = Array.from({ length: side }, () => new Uint8Array(side));
  const put = (x, y, on) => { dark[y][x] = Number(on); fixed[y][x] = 1; };
  const square = (cx, cy, far) => {
    for (let y = cy - far; y <= cy + far; y += 1) for (let x = cx - far; x <= cx + far; x += 1) {
      const from = Math.max(Math.abs(x - cx), Math.abs(y - cy));
      if (x >= 0 && y >= 0 && x < side && y < side) put(x, y, far === 4 ? from !== 2 && from !== 4 : from !== 1);
    }
  };
  for (let at = 0; at < side; at += 1) { put(6, at, at % 2 === 0); put(at, 6, at % 2 === 0); }
  for (const [x, y] of [[3, 3], [side - 4, 3], [3, side - 4]]) square(x, y, 4);
  const spots = places(version);
  for (const x of spots) for (const y of spots) if (!((x === 6 && y === 6) || (x === 6 && y === side - 7) || (x === side - 7 && y === 6))) square(x, y, 2);
  if (version > 6) {
    let rest = version;
    for (let at = 0; at < 12; at += 1) rest = (rest << 1) ^ ((rest >> 11) * 0x1f25);
    const bits = (version << 12) | rest;
    for (let at = 0; at < 18; at += 1) { const [a, b] = [side - 11 + (at % 3), Math.floor(at / 3)]; put(a, b, (bits >> at) & 1); put(b, a, (bits >> at) & 1); }
  }
  const format = (mask) => {
    const data = (LEVEL[level] << 3) | mask;
    let rest = data;
    for (let at = 0; at < 10; at += 1) rest = (rest << 1) ^ ((rest >> 9) * 0x537);
    const bits = ((data << 10) | rest) ^ 0x5412;
    const bit = (at) => (bits >> at) & 1;
    for (let at = 0; at < 6; at += 1) put(8, at, bit(at));
    put(8, 7, bit(6)); put(8, 8, bit(7)); put(7, 8, bit(8));
    for (let at = 9; at < 15; at += 1) put(14 - at, 8, bit(at));
    for (let at = 0; at < 8; at += 1) put(side - 1 - at, 8, bit(at));
    for (let at = 8; at < 15; at += 1) put(8, side - 15 + at, bit(at));
    put(8, side - 8, 1);
  };
  format(0);
  return { side, dark, fixed, format };
};

// How hard a code is to read: long lines, blocks, what looks like a corner, too much of one colour.
const LIKE = [[1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0], [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]];
const trouble = (dark) => {
  const side = dark.length;
  let found = 0;
  let sum = 0;
  for (const at of [(a, b) => dark[a][b], (a, b) => dark[b][a]]) {
    for (let a = 0; a < side; a += 1) {
      for (let b = 0, run = 0; b < side; b += 1) {
        run = b && at(a, b) === at(a, b - 1) ? run + 1 : 1;
        if (run === 5) found += 3; else if (run > 5) found += 1;
        for (const like of LIKE) if (b + 11 <= side && like.every((one, next) => one === at(a, b + next))) found += 40;
      }
    }
  }
  for (let y = 0; y < side; y += 1) for (let x = 0; x < side; x += 1) {
    sum += dark[y][x];
    if (x && y && dark[y][x] === dark[y - 1][x] && dark[y][x] === dark[y][x - 1] && dark[y][x] === dark[y - 1][x - 1]) found += 3;
  }
  return found + Math.floor(Math.abs(sum * 20 - side * side * 10) / (side * side)) * 10;
};

/** The squares of a text's code, a line at a time, 1 for a dark one; null when it is too long for a code a phone reads. */
export const squares = (text) => {
  const bytes = new TextEncoder().encode(text);
  const fits = (version, level) => bytes.length * 8 + head(version) <= room(version, level) * 8;
  let version = 1;
  while (version <= LAST && !fits(version, "L")) version += 1;
  if (version > LAST) return null;
  const level = fits(version, "M") ? "M" : "L";
  const { side, dark, fixed, format } = empty(version, level);
  const data = words(bytes, version, level);
  let at = 0;
  for (let right = side - 1; right > 0; right -= 2) {
    if (right === 6) right = 5;
    for (let down = 0; down < side; down += 1) for (const x of [right, right - 1]) {
      const y = ((right + 1) & 2) === 0 ? side - 1 - down : down;
      if (!fixed[y][x] && at < data.length * 8) { dark[y][x] = (data[at >> 3] >> (7 - (at & 7))) & 1; at += 1; }
    }
  }
  const turn = (mask) => { for (let y = 0; y < side; y += 1) for (let x = 0; x < side; x += 1) if (!fixed[y][x] && MASKS[mask](x, y) === 0) dark[y][x] ^= 1; };
  let best = [Infinity, 0];
  for (let mask = 0; mask < 8; mask += 1) {
    turn(mask); format(mask);
    const found = trouble(dark);
    if (found < best[0]) best = [found, mask];
    turn(mask);
  }
  turn(best[1]); format(best[1]);
  return dark.map((line) => [...line]);
};

/** The code as one path, for an <svg> of `side` units: its margin of four squares is in it. */
export const path = (code) => ({
  side: code.length + 8,
  line: code.flatMap((line, y) => line.map((on, x) => (on ? `M${x + 4} ${y + 4}h1v1h-1z` : ""))).join(""),
});
