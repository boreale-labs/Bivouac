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
    if (matchMedia("(max-width: 37.5em)").matches) inside.querySelector(".file-facts details")?.removeAttribute("open");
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
    // An address that names a part of the sheet: it was not there yet.
    if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
  } catch {
    // Nothing more came: the page stands as it is, with the way to the others.
    place.remove();
    document.documentElement.classList.remove("js");
  }
})();
