// The copy of the camp that opens without internet (site/README.md, "Without internet"): kept here, read by sw.js.
// It holds the camp's page in the visitor's language, what that page asks for, cut down to the homebrews of the camp,
// and the sheets of those the visitor has opened. No request is made that would tell the server which they are: the
// lists are asked for whole, and a sheet or an icon is kept only when the browser has just shown it.
const NAME = "bivouac-camp";
const SCHEMA = 1;
// Besides what the camp's page names itself: what its scripts bring, and what a sheet has of its own.
const MORE = ["assets/slim.css", "assets/sheet.js", "assets/inflate.js", "assets/offline.js", "assets/qr.js", "assets/camp-link.js", "assets/carry.js", "assets/camps.js", "assets/camps.css", "assets/backup.js", "assets/backup-page.js", "assets/postcard.js", "assets/likes.js", "assets/morph.js", "assets/standin/controllers.svg", "assets/standin/emulators.svg", "assets/standin/files.svg", "assets/standin/games.svg", "assets/standin/launchers.svg", "assets/standin/media.svg", "assets/standin/mods.svg", "assets/standin/network.svg", "assets/standin/overlays.svg", "assets/standin/saves.svg", "assets/standin/stores.svg", "assets/standin/streaming.svg", "assets/standin/system.svg", "assets/standin/themes.svg"];

const whole = (address) => new URL(address, location.href).href;
const noteOf = (root) => whole(`${root}kept.json`);
const written = (value, type) => new Response(value, { headers: { "Content-Type": type } });

/** What is kept: {schema, date, home, link, keys, lists, said, risks, versions, changes}; null without a copy. */
export const read = async (root) => {
  const found = await caches.match(noteOf(root), { cacheName: NAME });
  const camp = found ? await found.json() : null;
  return camp?.schema === SCHEMA ? camp : null;
};
const newer = async (root) => {
  const found = await caches.match(noteOf(root), { cacheName: NAME });
  return found ? (await found.json()).schema > SCHEMA : false;
};

// Where the pictures are served (docs/assets.md).
const PICTURES = `${document.body.dataset.assets}pictures/`;
const ask = async (address, options) => {
  const answer = await fetch(address, options);
  if (!answer.ok || !answer.url.startsWith(location.origin)) throw new Error(address);
  return answer;
};
const json = async (address) => {
  const found = await (await ask(address)).json();
  if (found.schema !== 1) throw new Error(`${address} is not of schema 1`);
  return found;
};
const only = (from, ids) => Object.fromEntries(Object.entries(from).filter(([id]) => ids.has(id)));

// A page as it is kept: it says so itself, with the day of what it knows, and is not counted as a visit.
const aged = (page, date) => page.replace("<body ", `<body data-kept="${date}" `).replace(/<script[^>]*umami\.js[^>]*><\/script>/, "");

const idOf = (path) => /\/(?:app|pictures)\/([a-z0-9-]+)\//.exec(path)?.[1];

/** Keeps the camp, or brings the copy up to date. `keys` are the camp's (jksv@switch), `link` what follows the # of its
 * address, `sheets` the way to the sheets the language reads. Unless `again`, a copy that already holds them, of the same day, stays as it is. */
export const keep = async ({ root, home, sheets = home, keys, link, again = false }) => {
  if (!keys.length) return forget(root);
  if (await newer(root)) return null;
  const here = whole(home);
  const before = await read(root);
  const versions = await json(`${root}api/1/versions.json`);
  if (!again && before && before.date === versions.date && before.home === here && before.link === link) return before;

  const ids = new Set(keys.map((key) => key.split("@")[0]));
  const consoles = [...new Set(keys.map((key) => key.split("@")[1]))];
  const [texts, risks, changes, ...lists] = await Promise.all([`${home}texts.json`, `${home}risks.json`, `${root}api/1/changes.json`, ...consoles.map((one) => `${root}apps/${one}/rows.json`)].map(json));
  const camp = {
    schema: SCHEMA, date: versions.date, home: here, link, keys,
    lists: Object.fromEntries(consoles.map((one, at) => [one, lists[at].apps.filter((app) => keys.includes(`${app.id}@${one}`))])),
    said: only(texts.said, ids), risks: only(risks.risks, ids),
    versions: Object.fromEntries(Object.entries(versions.versions).filter(([key]) => keys.includes(key))),
    changes: { at: changes.at, changes: changes.changes.filter(({ id }) => ids.has(id)) },
  };

  const main = whole(`${home}camp/`);
  const page = await (await ask(main)).text();
  const inside = new DOMParser().parseFromString(page, "text/html");
  const small = matchMedia("(max-width: 480px)").matches ? "-phone" : "";
  const parts = new Set([
    ...[...inside.querySelectorAll('link[rel="stylesheet"], link[rel="icon"], link[rel="preload"], link[rel="manifest"], script[src], .top img')]
      .map((one) => new URL(one.getAttribute("href") ?? one.getAttribute("src"), main).href),
    ...[...MORE, `assets/landscape/night${small}.webp`, `assets/landscape/dawn${small}.webp`].map((one) => whole(root + one)),
    // A variant with no sheets of its own reads its closest language's, whose frame.js calls the variant's.
    ...["words.json", "frame.js"].map((one) => whole(home + one)), whole(`${sheets}frame.js`),
  ].filter((one) => one.startsWith(location.origin) && !one.endsWith("/umami.js")));
  // All of it is here before any of it is written: a copy is never half of one day and half of another.
  const files = await Promise.all([...parts].map(async (one) => {
    const answer = await ask(one);
    return [one, written(await answer.blob(), answer.headers.get("Content-Type"))];
  }));

  await navigator.serviceWorker.register(`${root}sw.js`, { scope: root, updateViaCache: "none" });
  const cache = await caches.open(NAME);
  await Promise.all([...files, [main, written(aged(page, versions.date), "text/html; charset=utf-8")]].map(([address, answer]) => cache.put(address, answer)));
  await cache.put(noteOf(root), written(JSON.stringify(camp), "application/json"));
  const wanted = new Set([...parts, main, noteOf(root)]);
  for (const { url } of await cache.keys()) if (!(ids.has(idOf(url)) || wanted.has(url))) await cache.delete(url);
  // Before 2026-12-27 the icons were the site's own: those a copy holds are kept under their new address too, so that
  // the camp just written shows them. The old ones stay for the sheets kept before. In April 2027 this goes, with
  // `pictures` in sw.js's PARTS, and what is still under `old` is removed.
  const old = whole(`${root}pictures/`);
  for (const { url } of await cache.keys()) {
    if (!url.startsWith(old)) continue;
    const moved = PICTURES + url.slice(old.length);
    if (!await cache.match(moved)) await cache.put(moved, await cache.match(url));
  }
  return camp;
};

/** The sheet the visitor is reading, when it is of their camp: a second reading of what the browser has just loaded. */
export const keepSheet = async (root, id) => {
  const camp = await read(root);
  if (!camp?.keys.some((key) => key.startsWith(`${id}@`))) return;
  const [page, rest] = await Promise.all([location.pathname, `${root}app/${id}/sheet.json.gz`].map((one) => ask(one, { cache: "force-cache" })));
  const [text, more] = [await page.text(), await rest.blob()];
  const cache = await caches.open(NAME);
  for (const { url } of await cache.keys()) if (url.includes(`/app/${id}/`)) await cache.delete(url);
  await cache.put(whole(`${root}app/${id}/sheet.json.gz`), written(more, "application/gzip"));
  await cache.put(location.origin + location.pathname, written(aged(text, camp.date), "text/html; charset=utf-8"));
};

/** The icons shown, of the homebrews of the camp. They are served apart, where the pages' policy lets a page show a
 * picture and read none: sw.js, which that policy does not bind, takes them from the browser's cache and keeps them. */
export const keepIcons = async (root) => {
  const camp = await read(root);
  if (!camp) return;
  const ids = new Set(camp.keys.map((key) => key.split("@")[0]));
  const shown = new Set([...document.querySelectorAll("img.tile.logo")].filter((one) => one.complete && one.naturalWidth && one.src.startsWith(PICTURES) && ids.has(idOf(one.src))).map(({ src }) => src));
  const cache = await caches.open(NAME);
  const wanted = [];
  for (const src of shown) if (!await cache.match(src)) wanted.push(src);
  const own = wanted.length ? await navigator.serviceWorker.getRegistration(whole(root)) : null;
  own?.active?.postMessage({ keep: wanted });
};

/** What the copy weighs, and how many sheets it holds. */
export const measure = async () => {
  const cache = await caches.open(NAME);
  const answers = await Promise.all((await cache.keys()).map(async ({ url }) => [url, (await (await cache.match(url)).blob()).size]));
  return { size: answers.reduce((sum, [, size]) => sum + size, 0), sheets: answers.filter(([url]) => /\/app\/[a-z0-9-]+\/$/.test(url)).length };
};

/** An empty camp leaves nothing behind. */
export const forget = async (root) => {
  await caches.delete(NAME);
  const own = await navigator.serviceWorker.getRegistration(whole(root));
  if (own?.scope === whole(root)) await own.unregister();
  return null;
};
