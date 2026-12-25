// The rest of a sheet, written once for every language (tools/sheet_page.py, rest): the page has what
// a visitor came for; this brings the numbers and the captures, the scale, its life, its notes and its
// file. On an author's page, their homebrews as a list shows them. tools/whole.py does the same.
(async () => {
  "use strict";
  const place = document.querySelector("#rest");
  if (!place) return;
  const others = document.querySelectorAll(".others");
  try {
    const [sheet, words] = await window.sheet;
    if (sheet.schema !== 1 || words.schema !== 1) throw new Error("another schema");
    const { told, made, said } = window.once;
    const { lang } = document.body.dataset;
    const known = Object.fromEntries([...document.querySelectorAll(".others li")].map((one) => [one.querySelector("a").pathname.split("/").at(-2), one.querySelector("span").innerHTML]));
    for (const [id, texts] of Object.entries(sheet.said ?? {})) if (texts[lang]) known[id] = texts[lang];
    // What goes in the page's own half, each at its place; not twice in a page of before, still in the browser's cache.
    const { trail, level: mark, keep, numbers, shots } = sheet.top ?? {};
    const add = (there, html, put) => {
      if (!html || document.querySelector(there)) return;
      const part = made(told(html, words, known));
      document.dispatchEvent(new CustomEvent("rows", { detail: part }));
      put(part);
    };
    const [what, actions] = [document.querySelector(".sheet-what"), document.querySelector(".sheet-get .actions")];
    add(".trail a", trail, (part) => document.querySelector(".trail").append(part));
    add(".own-level", mark, (part) => what.insertBefore(part, what.querySelector(".instead")));
    add(".keep", keep, (part) => actions.append(part));
    add(".figures", numbers, (part) => actions.after(part));
    add("#shots", shots, (part) => document.querySelector("#summary").after(part));
    document.body.dataset.whole = "";
    const inside = made(told(sheet.rest, words, known));
    // What few come for is folded on a phone.
    if (matchMedia("(max-width: 37.5em)").matches) for (const tight of inside.querySelectorAll("details.tight")) tight.open = false;
    // Its summary stays at hand under the header, and says which part is being read.
    const summary = inside.querySelector(".summary");
    if (summary) document.querySelector("#summary").replaceWith(summary);
    document.querySelector(".sky").insertAdjacentHTML("afterbegin", sheet.land ?? "");
    // Those folded away have their words when they are looked at.
    for (const folded of inside.querySelectorAll("details")) {
      const late = folded.querySelectorAll("[data-late]");
      if (late.length) folded.addEventListener("toggle", async () => { const all = await said(); for (const one of late) one.innerHTML = all[one.dataset.late] ?? ""; }, { once: true });
    }
    document.dispatchEvent(new CustomEvent("rows", { detail: inside }));
    place.replaceWith(inside);
    for (const one of others) one.remove();
    const level = document.querySelector(".own-level a");
    if (level && document.querySelector("#quality")) level.href = "#quality";
    if (!summary) return;
    const ways = new Map([...summary.querySelectorAll("a")].map((way) => [document.querySelector(way.hash), way]));
    const row = summary.querySelector("ul");
    const seen = new Set();
    const reading = new IntersectionObserver((entries) => {
      for (const { target, isIntersecting } of entries) seen[isIntersecting ? "add" : "delete"](target);
      const here = [...document.querySelectorAll("main > section")].findLast((part) => seen.has(part));
      if (!here) return;
      // A part without a name of its own is said with the one before it.
      const before = [...ways.keys()].filter((part) => part === here || part.compareDocumentPosition(here) & Node.DOCUMENT_POSITION_FOLLOWING).at(-1);
      for (const [part, way] of ways) {
        if (part !== before) { way.removeAttribute("aria-current"); continue; }
        if (way.hasAttribute("aria-current")) continue;
        way.setAttribute("aria-current", "location");
        row.scrollTo({ left: way.offsetLeft - (row.clientWidth - way.offsetWidth) / 2 });
      }
    }, { rootMargin: "-25% 0px -70%" });
    for (const part of document.querySelectorAll("main > section")) reading.observe(part);
    // An address that names a part of the sheet: it was not there yet.
    if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
  } catch {
    // Nothing more came: the page stands as it is, with the way to the others.
    place.remove();
    document.querySelector("#summary")?.remove();
    document.body.dataset.whole = "";
    document.documentElement.classList.remove("js");
  }
})();
