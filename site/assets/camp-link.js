// The address of a camp, as a link or a QR code (docs/interoperability.md, "A camp"), with nothing of the page so that
// the tests run it (tests/test_camp.py).

const PRIVATE = /^(?:10\.\d+\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|192\.168\.\d+\.\d+)$/;

/** What a camp's address holds, after its #: {"switch": ["jksv"]}. `consoles` are those Bivouac knows; the rest is skipped. */
export const camps = (hash, consoles) => {
  const found = {};
  for (const [name, ids] of new URLSearchParams(hash.replace(/^#/, ""))) {
    const good = ids.split(",").filter((id) => /^[a-z0-9-]+$/.test(id));
    if (consoles.includes(name) && good.length) found[name] = [...new Set([...(found[name] ?? []), ...good])];
  }
  return found;
};
export const written = (found) => Object.entries(found).map(([name, ids]) => `${name}=${ids.join(",")}`).join("&");

/** What someone pastes, a whole link or only what follows its #; "" when no camp is in it. */
export const pasted = (text, consoles) => {
  const at = text.indexOf("#");
  return written(camps(text.slice(at + 1).trim(), consoles));
};

/** Where a console waits for a camp: `to=192.168.1.20:8080/k7Qm2xWd`, on the visitor's own network, never elsewhere. {host, address}, or null. */
export const waiting = (hash) => {
  const to = new URLSearchParams(hash.replace(/^#/, "")).get("to");
  const [, host, port, code] = /^([\d.]+):(\d{4,5})\/([A-Za-z0-9_-]{8,64})$/.exec(to ?? "") ?? [];
  if (!host || !PRIVATE.test(host) || host.split(".").some((part) => Number(part) > 255 || String(Number(part)) !== part)) return null;
  return Number(port) >= 1024 && Number(port) <= 65535 ? { host, address: `http://${host}:${Number(port)}/${code}` } : null;
};
