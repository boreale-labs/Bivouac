// The rest of a sheet, written once for every language (tools/sheet_page.py, rest): the
// page has what a visitor came for; this brings the scale, its life, its notes and its file.
(async () => {
  "use strict";
  const place = document.querySelector("#rest");
  if (!place) return;
  const others = document.querySelector(".others");
  try {
    const [sheet, words] = await window.sheet;
    if (sheet.schema !== 1 || words.schema !== 1) throw new Error("another schema");
    const { told, made, said } = window.once;
    const known = Object.fromEntries([...document.querySelectorAll("[data-said]")].map((one) => [one.dataset.said, one.querySelector("span").innerHTML]));
    const inside = made(told(sheet.rest, words, known));
    // What few come for is folded on a phone.
    if (matchMedia("(max-width: 37.5em)").matches) for (const tight of inside.querySelectorAll("details.tight")) tight.open = false;
    // Its summary stays at hand under the header, and says which part is being read.
    const summary = inside.querySelector(".summary");
    document.querySelector("#summary").replaceWith(summary);
    document.querySelector(".sky").insertAdjacentHTML("afterbegin", sheet.land);
    // Those folded away have their words when they are looked at.
    for (const folded of inside.querySelectorAll("details")) {
      const late = folded.querySelectorAll("[data-late]");
      if (late.length) folded.addEventListener("toggle", async () => { const all = await said(); for (const one of late) one.innerHTML = all[one.dataset.late] ?? ""; }, { once: true });
    }
    document.dispatchEvent(new CustomEvent("rows", { detail: inside }));
    place.replaceWith(inside);
    others?.remove();
    const level = document.querySelector(".own-level a");
    if (level && document.querySelector("#quality")) level.href = "#quality";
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
    document.documentElement.classList.remove("js");
  }
})();
