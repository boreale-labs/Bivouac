// The page of the news (tools/news_page.py): a console or the camp's alone, a list's first ones and the others behind a
// button, and the authors' words, asked for when one of them is opened. Loaded after camp.js, which knows the camp.
(() => {
  "use strict";
  const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
  const filters = document.querySelector(".news-filters");
  const { camp, once } = window;
  const { console: picked, mine } = filters.elements;
  filters.querySelector(".only").hidden = !camp?.usable;

  // ---- What its author says of a release: the same words in every language, in one file.
  for (const one of all("details[data-notes]")) {
    one.addEventListener("toggle", async () => {
      if (!one.open || one.querySelector(".notes")) return;
      const words = Object.assign(document.createElement("blockquote"), { className: "notes", lang: "und", translate: true });
      one.querySelector("summary").after(words);
      try {
        const { notes } = await once.read(`${document.body.dataset.root}news/notes.json`);
        words.append(once.made(notes[one.dataset.notes] ?? ""));
      } catch { /* The way to the release's page is under it. */ }
      if (!words.childNodes.length) words.remove();
    });
  }

  // ---- The filters.
  const lists = all(".first-ones").map((one) => {
    const [first, rest] = all("ul", one).filter((list) => list.closest(".first-ones") === one);
    return { first, rest, items: [...first.children, ...rest.children], most: Number(one.dataset.first), tucked: one.querySelector(".tucked") };
  });
  const left = (inside) => all("[data-consoles]:not([hidden])", inside).length;
  const kinds = (inside) => new Set(all("[data-id]:not([hidden])", inside).map((one) => one.dataset.id)).size;       // one for two devices is one
  const weeks = all(".week");
  const show = () => {
    const console = picked.value;
    const own = mine.checked ? new Set(camp.keys()) : null;
    for (const row of all("main [data-id][data-consoles]")) {
      const consoles = row.dataset.consoles.split(" ");
      row.hidden = Boolean((console && !consoles.includes(console)) || (own && !consoles.some((name) => own.has(`${row.dataset.id}@${name}`))));
    }
    // Many that came in on one day: a device chosen is open at once; the camp's alone are named, not counted by need.
    for (const device of all("[data-device]")) {
      device.hidden = Boolean((console && device.dataset.device !== console) || (own && !left(device)));
      device.firstElementChild.open = !device.hidden && Boolean(console || own);
      device.querySelector(".wave-needs").hidden = Boolean(own);
    }
    // As many first ones as before, out of those that are left.
    for (const { first, rest, items, most, tucked } of lists) {
      const some = items.filter((item) => !item.hidden);
      const open = some.length <= most + 1 ? some.length : most;
      first.replaceChildren(...some.slice(0, open));
      rest.replaceChildren(...some.slice(open), ...items.filter((item) => item.hidden));
      const summary = tucked.querySelector("summary");
      summary.textContent = summary.dataset.words.replace("{n}", once.number(some.length - open));
      tucked.hidden = open === some.length;
    }
    for (const part of all("#risks, .arrivals, .turned, .day-what > .first-ones, .day-what > .apps")) part.hidden = !left(part);
    // A day with nothing left in it goes too, then a week.
    for (const day of all(".day")) day.hidden = !day.querySelector(".day-what > :not([hidden])");
    for (const week of weeks) week.hidden = !week.querySelector(".day:not([hidden])");
    // The page has only some of those that came in on a busy day: the title counts them all.
    for (const title of all(".arrivals h4")) {
      title.textContent = title.dataset.words.replace("{n}", once.number(own ? kinds(title.closest(".arrivals")) : JSON.parse(title.dataset.counts)[console] ?? 0));
    }
    // Nothing in the open week: the latest one that has something.
    const seen = weeks.filter((week) => !week.hidden);
    if (seen.length && !seen.some((week) => week.matches("div, [open]"))) seen[0].open = true;
    document.querySelector(".news-none").hidden = Boolean(seen.length);
  };
  filters.classList.add("ready");
  filters.addEventListener("change", show);
  filters.addEventListener("submit", (event) => event.preventDefault());
  camp?.onchange(() => { if (mine.checked) show(); });
  // A choice the browser kept from before.
  if (picked.value || mine.checked) show();
})();
