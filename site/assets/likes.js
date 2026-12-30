// Recommendations (site/README.md): the 👍 of each sheet, read from the branch `likes` when a list or a sheet is
// looked at, and shown on their rows and at the head of the comments. A homebrew with none shows nothing: it is
// not a grade. On a sheet, the comments' frame says the number as it is now (talk.js).
(() => {
  "use strict";
  const ADDRESS = "https://raw.githubusercontent.com/boreale-labs/Bivouac/likes/likes.json";
  const THUMB = "M2 7h2.500v7H2zM6 14V7l3-5.500c1.500 0 2 1 1.700 2.500L10.200 6H13c1 0 1.700 .9 1.500 1.900l-1.100 4.900c-.2.700-.8 1.200-1.500 1.200z";
  let counts = null;
  const of = (id) => (counts && Object.hasOwn(counts, id) && Number(counts[id]) > 0 ? Math.floor(counts[id]) : 0);
  globalThis.likes = { of };
  if (typeof document === "undefined") return;

  const thumb = () => {
    const drawing = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    for (const [key, value] of Object.entries({ class: "thumb", viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" })) drawing.setAttribute(key, value);
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", THUMB);
    drawing.append(path);
    return drawing;
  };
  // `label` is the page's « Recommendations: {n} »: read aloud and on hover; the eye gets the thumb and the number.
  const show = (place, many, label) => {
    place.querySelector(":scope > .liked")?.remove();
    if (!many) return;
    const said = label.replace("{n}", many.toLocaleString(document.documentElement.lang || "en"));
    const mark = Object.assign(document.createElement("span"), { className: "liked", title: said });
    const read = Object.assign(document.createElement("span"), { className: "sr", textContent: said });
    const seen = Object.assign(document.createElement("span"), { textContent: many.toLocaleString(document.documentElement.lang || "en") });
    seen.setAttribute("aria-hidden", "true");
    mark.append(thumb(), seen, read);
    place.append(mark);
  };
  const rows = (inside) => {
    const label = document.querySelector("[data-liked]")?.dataset.liked;
    if (!counts || !label) return;
    const found = inside.matches?.(".app[data-id]") ? [inside] : inside.querySelectorAll(".app[data-id]");
    for (const row of found) {
      const place = row.querySelector(".app-version");
      if (place) show(place, of(row.dataset.id), label);
    }
  };
  const head = (inside) => {
    const place = inside.querySelector?.("[data-likes]");
    if (place && counts) show(place, of(place.dataset.likes), place.dataset.word);
  };

  let asked = false;
  const read = async () => {
    // A sheet read from the copy kept for no internet (offline.js) has no one to ask.
    if (asked || document.body.dataset.kept) return;
    asked = true;
    try {
      const answer = await fetch(ADDRESS, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
      if (!answer.ok) return;
      const file = await answer.json();
      // A file of another shape counts for nothing.
      if (file.schema !== 1) return;
      counts = file.sheets;
    } catch { return; /* Out of reach: the same. */ }
    rows(document);
    head(document);
    document.dispatchEvent(new CustomEvent("likes"));
  };
  // A list has its rows in the page; a sheet's part comes with the rest of it (sheet.js), which says so before.
  document.addEventListener("rows", (event) => {
    if (event.detail.querySelector?.("[data-likes]")) read().then(() => head(document));
    rows(event.detail);
  });
  // The frame's own count, newer than the file.
  document.addEventListener("liked", (event) => {
    const place = document.querySelector("#comments [data-likes]");
    if (place && Number.isInteger(event.detail)) show(place, event.detail, place.dataset.word);
  });
  if (document.querySelector("[data-liked], [data-likes]")) read();
})();
