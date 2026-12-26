// The camp without internet (site/README.md, "Without internet"). This only reads the copy that assets/offline.js
// keeps: the visitor's camp and the sheets of it they have opened. With an answer from the site, the page is the
// site's own; nothing else is ever kept, and nothing is asked for that the page did not ask for itself.
"use strict";
const NAME = "bivouac-camp";
const ROOT = new URL("./", location.href);
const WAIT = 4000;          // ms without an answer before a page is taken from the copy, when there is one
// Where the pictures are served (docs/assets.md): the icons of the camp are kept from there.
const PICTURES = "https://assets.bivouac.boreale.dev/pictures/";
// `pictures`: the icons a copy made before 2026-12-27 names, when they were the site's own. It leaves with them, in
// April 2027 (offline.js, keep()).
const PARTS = /\/(?:assets|pictures)\/|\/(?:frame\.js|words\.json|sheet\.json(?:\.gz)?|camp\.webmanifest)$/;

const copyOf = (address) => caches.match(address, { cacheName: NAME }).catch(() => undefined);
const kept = async () => {
  const found = await copyOf(new URL("kept.json", ROOT).href);
  const camp = found && await found.json();
  return camp?.schema === 1 ? camp : null;
};
const old = new Set();      // the pages open that came from the copy: their parts come from it too

// The site at another address: a camp stays behind in the browser, so it goes along in the link (docs/interoperability.md).
const moved = async () => {
  const path = "api/1/versions.json";
  const answer = await fetch(new URL(path, ROOT), { cache: "no-store" });
  const to = new URL(answer.url);
  return answer.redirected && to.origin !== location.origin && to.protocol === location.protocol && to.pathname.endsWith(`/${path}`) ? to.href.slice(0, -path.length) : "";
};
const along = async (page, camp) => {
  const main = `${camp.home}camp/`;
  // Once from any page, then each time the old camp is asked for.
  if (page !== main && camp.moved) return null;
  const to = await moved();
  if (!to || !camp.link) return null;
  const cache = await caches.open(NAME);
  await cache.put(new URL("kept.json", ROOT).href, new Response(JSON.stringify({ ...camp, moved: true }), { headers: { "Content-Type": "application/json" } }));
  return Response.redirect(`${to}${main.slice(ROOT.href.length)}#${camp.link}&moved=1`);
};

async function page(event) {
  const { origin, pathname } = new URL(event.request.url);
  const address = origin + pathname;
  const copy = await copyOf(address);
  const fromCopy = () => { if (event.resultingClientId) old.add(event.resultingClientId); return copy; };
  // The browser's own cache may answer for ten minutes: a page there is a copy asks the site itself, or without internet
  // it would neither say its day nor know that the page wanted is out of reach.
  const asked = copy ? fetch(event.request, { cache: "no-cache" }) : fetch(event.request);
  try {
    const answer = await (copy ? Promise.race([asked, new Promise((_, no) => { setTimeout(no, WAIT); })]) : asked);
    if (answer.type === "opaqueredirect") {
      const camp = await kept().catch(() => null);
      return (camp && await along(address, camp).catch(() => null)) || answer;
    }
    return copy && answer.status >= 500 ? fromCopy() : answer;
  } catch (error) {
    asked.catch(() => {});
    if (copy) return fromCopy();
    const camp = await kept();
    if (!camp) throw error;
    // Another page: the camp says that it needs the internet. The camp in another language: the one there is.
    return Response.redirect(`${camp.home}camp/${/\/camp\/(?:index\.html)?$/.test(pathname) ? "" : `#away=${encodeURIComponent(pathname.slice(ROOT.pathname.length))}`}`);
  }
}

async function part(event) {
  const copy = await copyOf(event.request.url);
  if (copy && old.has(event.clientId)) return copy;
  try { return await fetch(event.request); } catch (error) { if (copy) return copy; throw error; }
}

// The icons a page of the camp has just shown (offline.js, keepIcons), of the camp's homebrews only: read again from
// the browser's own cache, so that the server learns nothing more, and asked for as another site's, so that the copy
// can be weighed and drawn on the postcard.
async function keepIcons(addresses) {
  const camp = await kept();
  const ids = new Set((camp?.keys ?? []).map((key) => key.split("@")[0]));
  const cache = await caches.open(NAME);
  for (const address of addresses) {
    if (typeof address !== "string" || !address.startsWith(PICTURES) || !ids.has(address.slice(PICTURES.length).split("/")[0])) continue;
    const answer = await fetch(address, { mode: "cors", credentials: "omit", cache: "force-cache" });
    if (answer.ok) await cache.put(address, new Response(await answer.blob(), { headers: { "Content-Type": "image/webp" } }));
  }
}

addEventListener("install", () => skipWaiting());
addEventListener("activate", (event) => event.waitUntil(clients.claim()));
addEventListener("message", (event) => {
  if (Array.isArray(event.data?.keep)) event.waitUntil(keepIcons(event.data.keep).catch(() => {}));
});
addEventListener("fetch", (event) => {
  const { method, mode, url } = event.request;
  if (method !== "GET") return;
  if (url.startsWith(PICTURES)) { event.respondWith(part(event)); return; }
  if (!url.startsWith(ROOT.href)) return;
  if (mode === "navigate") event.respondWith(page(event));
  else if (PARTS.test(new URL(url).pathname)) event.respondWith(part(event));
});
