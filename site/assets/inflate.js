// Opens a gzip file (RFC 1951, 1952) where the browser cannot by itself (no DecompressionStream: Safari before
// 16.4, so an iPhone 7). frame.js asks for it only then. It has nothing of the page, so that the tests run it.
const ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];

// The codes of a block, from the length of each: how many there are of each length, and the symbols in their order.
const codes = (lengths) => {
  const counts = new Uint16Array(16);
  for (const length of lengths) counts[length] += 1;
  counts[0] = 0;
  const symbols = [];
  for (let length = 1; length < 16; length += 1) lengths.forEach((one, symbol) => { if (one === length) symbols.push(symbol); });
  return { counts, symbols };
};
const FIXED = [codes(Array.from({ length: 288 }, (_, at) => (at < 144 ? 8 : at < 256 ? 9 : at < 280 ? 7 : 8))), codes(Array(30).fill(5))];

/** The bytes in a gzip file, a Uint8Array. */
export const gunzip = (data) => {
  if (data[0] !== 0x1f || data[1] !== 0x8b) throw new Error("not a gzip file");
  let at = 10;
  if (data[3] & 4) at += 2 + data[at] + 256 * data[at + 1];
  for (const flag of [8, 16]) if (data[3] & flag) at = data.indexOf(0, at) + 1;
  if (data[3] & 2) at += 2;

  const size = data.length;
  const out = new Uint8Array(data[size - 4] + 256 * data[size - 3] + 65536 * data[size - 2] + 16777216 * data[size - 1]);
  let [held, bits, end] = [0, 0, 0];
  const take = (count) => {
    while (bits < count) {
      if (at >= size) throw new Error("the file is cut");
      held |= data[at] << bits;
      at += 1;
      bits += 8;
    }
    const value = held & ((1 << count) - 1);
    held >>>= count;
    bits -= count;
    return value;
  };
  const symbol = ({ counts, symbols }) => {
    let [code, first, index] = [0, 0, 0];
    for (let length = 1; length < 16; length += 1) {
      code |= take(1);
      if (code - counts[length] < first) return symbols[index + code - first];
      index += counts[length];
      first = (first + counts[length]) << 1;
      code <<= 1;
    }
    throw new Error("no such code");
  };
  const written = () => {
    const [many, far, own] = [take(5) + 257, take(5) + 1, take(4) + 4];
    const lengths = Array(19).fill(0);
    for (const one of ORDER.slice(0, own)) lengths[one] = take(3);
    const first = codes(lengths);
    const found = [];
    while (found.length < many + far) {
      const one = symbol(first);
      if (one < 16) found.push(one);
      else {
        const again = one === 16 ? found.at(-1) : 0;
        for (let left = one === 16 ? 3 + take(2) : one === 17 ? 3 + take(3) : 11 + take(7); left; left -= 1) found.push(again);
      }
    }
    return [codes(found.slice(0, many)), codes(found.slice(many))];
  };

  for (let last = 0; !last;) {
    last = take(1);
    const kind = take(2);
    if (kind === 3) throw new Error("no such block");
    if (kind === 0) {
      // As it is, from the next whole byte. No byte is held ahead: take() reads one only when it needs it.
      [held, bits] = [0, 0];
      const length = data[at] + 256 * data[at + 1];
      out.set(data.subarray(at + 4, at + 4 + length), end);
      at += 4 + length;
      end += length;
      continue;
    }
    const [texts, places] = kind === 1 ? FIXED : written();
    for (let one = symbol(texts); one !== 256; one = symbol(texts)) {
      if (one < 256) { out[end] = one; end += 1; continue; }
      // A copy of what is already there: its length, then how far back.
      const long = one - 257;
      const more = long < 8 || long === 28 ? 0 : (long >> 2) - 1;
      const length = (long === 28 ? 258 : long < 8 ? long + 3 : ((4 + (long & 3)) << more) + 3) + take(more);
      const place = symbol(places);
      const extra = place < 4 ? 0 : (place >> 1) - 1;
      const back = (place < 4 ? place + 1 : ((2 + (place & 1)) << extra) + 1) + take(extra);
      for (let left = length; left; left -= 1) { out[end] = out[end - back]; end += 1; }
    }
  }
  if (end !== out.length) throw new Error("not its length");
  return out;
};
