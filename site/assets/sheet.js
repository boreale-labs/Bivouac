// The rest of a sheet, written once for every language (tools/sheet_page.py, rest): the page has what
// a visitor came for; this brings the numbers and the captures, the scale, its life, its notes and its
// file. On an author's page, their homebrews as a list shows them. tools/whole.py does the same.
(async () => {
  "use strict";
  // A game's cover that does not come leaves its first letter, drawn under it.
  for (const cover of document.querySelectorAll(".game-cover img")) {
    const drop = () => cover.remove();
    if (cover.complete && !cover.naturalWidth && cover.loading !== "lazy") drop();
    else cover.addEventListener("error", drop);
  }
  const place = document.querySelector("#rest");
  if (!place) return;
  const others = document.querySelectorAll(".others");
  // The part an address leads to, opened and in sight.
  const reach = () => {
    const part = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!part) return;
    for (let one = part.closest("details"); one; one = one.parentElement.closest("details")) one.open = true;
    part.scrollIntoView();
  };
  // Its name and its download, under the header once the first screen is gone.
  const atHand = (button, actions) => {
    const bar = Object.assign(document.createElement("div"), { className: "at-hand", inert: true });
    const line = document.createElement("div");
    const tile = document.querySelector(".tile.large").cloneNode(true);
    tile.classList.remove("large");
    const name = Object.assign(document.createElement("strong"), { textContent: document.querySelector("h1").textContent });
    line.append(tile, name, button);
    bar.append(line);
    document.querySelector("#main").before(bar);
    new IntersectionObserver(([{ isIntersecting, boundingClientRect }]) => { bar.inert = isIntersecting || boundingClientRect.top > 0; }, { rootMargin: "-64px 0px 0px" }).observe(actions);
  };
  // « Works for me » beside the sheet, under the card that leads to the file; on a narrow screen, after what it does.
  const beside = (fragment) => {
    const part = fragment.querySelector("#works"), get = document.querySelector(".sheet-get"), main = document.querySelector(".sheet-main");
    const side = Object.assign(document.createElement("div"), { className: "sheet-side" });
    const wide = matchMedia("(min-width: 56.3125em)");
    const put = () => {
      if (wide.matches) {
        get.before(side);
        side.append(get, part);
      } else {
        if (side.isConnected) side.replaceWith(get);
        main.after(part);
      }
    };
    wide.addEventListener("change", put);
    put();
  };
  // Its place in the sky: from the device whose sky the visitor comes from, and its neighbours with it in the middle.
  const neighbours = () => {
    let from = "";
    try { from = sessionStorage.getItem("bivouac-sky") || ""; } catch { /* None kept. */ }
    if (document.querySelector(`.who-for [data-draw="dv-${CSS.escape(from)}"]`)) {
      for (const way of document.querySelectorAll('a[href*="sky/?console="]')) way.href = way.href.replace(/console=[^&]*/, `console=${from}`);
    }
    const row = document.querySelector(".near-scroll");
    const own = row?.querySelector("[aria-current]");
    if (own) row.scrollLeft = own.offsetLeft - (row.clientWidth - own.offsetWidth) / 2;
  };
  try {
    const [sheet, words] = await window.sheet;
    if (sheet.schema !== 1 || words.schema !== 1) throw new Error("another schema");
    const { told, made, said } = window.once;
    const { lang, home, sheets } = document.body.dataset;
    // The page of the closest language, read in a variant that has no sheets of its own (frame.js): the words the
    // variant says otherwise (`near`, tools/build_site.py), and the way back to the variant's own pages.
    if (sheets !== home) {
      const words = sheet.near?.[lang] ?? {};
      const [from, to] = [sheets, home].map((one) => new URL(one, location.href).pathname);
      for (const part of document.querySelectorAll(".hero, #main")) {
        const texts = document.createTreeWalker(part, NodeFilter.SHOW_TEXT);
        for (let text = texts.nextNode(); text; text = texts.nextNode()) if (Object.hasOwn(words, text.data)) text.data = words[text.data];
        for (const way of part.querySelectorAll("a[href]")) {
          if (way.origin === location.origin && way.pathname.startsWith(from) && !/^(?:app|author)\//.test(way.pathname.slice(from.length))) way.pathname = to + way.pathname.slice(from.length);
        }
      }
    }
    const known = Object.fromEntries([...document.querySelectorAll(".others li")].map((one) => [one.querySelector("a").pathname.split("/").at(-2), one.querySelector("span").innerHTML]));
    for (const [id, texts] of Object.entries(sheet.said ?? {})) if (texts[lang]) known[id] = texts[lang];
    // What goes in the page's own half, each at its place; not twice in a page of before, still in the browser's cache.
    const { trail, keep, numbers, compare, shots, works, hand } = sheet.top ?? {};
    const add = (there, html, put) => {
      if (!html || document.querySelector(there)) return;
      const part = made(told(html, words, known));
      document.dispatchEvent(new CustomEvent("rows", { detail: part }));
      put(part);
    };
    const actions = document.querySelector(".sheet-get .actions");
    add(".trail a", trail, (part) => document.querySelector(".trail").append(part));
    add(".keep", keep, (part) => actions.append(part));
    add(".figures", numbers, (part) => (document.querySelector(".sheet-get .files") ?? actions).after(part));
    add(".compare-from", compare, (part) => actions.parentElement.append(part));
    add("#shots, .no-shot", shots, (part) => (document.querySelector(".sheet-media") ?? document.querySelector("#main")).prepend(part));
    add("#works", works, beside);
    add(".at-hand", hand, (part) => atHand(part, actions));
    document.body.dataset.whole = "";
    const inside = made(told(sheet.rest, words, known));
    // What few come for is folded on a phone.
    if (matchMedia("(max-width: 37.5em)").matches) for (const tight of inside.querySelectorAll("details.tight")) tight.open = false;
    document.querySelector(".sky").insertAdjacentHTML("afterbegin", sheet.land ?? "");
    // Those folded away have their words when they are looked at.
    for (const folded of inside.querySelectorAll("details")) {
      const late = folded.querySelectorAll("[data-late]");
      if (late.length) folded.addEventListener("toggle", async () => { const all = await said(); for (const one of late) one.innerHTML = all[one.dataset.late] ?? ""; }, { once: true });
    }
    document.dispatchEvent(new CustomEvent("rows", { detail: inside }));
    place.replaceWith(inside);
    window.talk?.();
    for (const one of others) one.remove();
    // An author's homebrews in the orders a list has, each part in its own; the address says which.
    const sort = document.querySelector(".author-sort select");
    if (sort) {
      const lists = [...document.querySelectorAll("#main ul.apps")].map((list) => ({ list, rows: [...list.children] }));
      const day = (row) => row.querySelector("time")?.dateTime ?? "", name = (row) => row.querySelector("a").textContent;
      const orders = { popularity: (a, b) => b.dataset.points - a.dataset.points, date: (a, b) => day(b).localeCompare(day(a)), name: (a, b) => name(a).localeCompare(name(b), lang) };
      const put = () => {
        for (const { list, rows } of lists) list.replaceChildren(...(orders[sort.value] ? [...rows].sort(orders[sort.value]) : rows));
        history.replaceState(history.state, "", location.pathname + (sort.value ? `?sort=${sort.value}` : "") + location.hash);
      };
      sort.addEventListener("change", put);
      const asked = new URLSearchParams(location.search).get("sort");
      if (Object.hasOwn(orders, asked)) { sort.value = asked; put(); }
    }
    const level = document.querySelector(".own-level a");
    if (level && document.querySelector("#quality")) level.href = "#quality";
    neighbours();
    // An address that names a part of the sheet: it was not there yet, and is closed.
    addEventListener("hashchange", reach);
    document.addEventListener("click", (event) => { const way = event.target.closest?.('a[href^="#"]'); if (way?.hash === location.hash) reach(); });
    reach();
  } catch {
    // Nothing more came: the page stands as it is, with the way to the others.
    place.remove();
    document.body.dataset.whole = "";
    document.documentElement.classList.remove("js");
  }
})();
