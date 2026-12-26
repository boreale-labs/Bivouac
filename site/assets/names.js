// Many names by letter (tools/site_parts.py, by_letter): a field that finds one, by the start of any of its words first, and
// where the page has them, the devices to keep the names of one. The address says what is asked, as a console's list does.
(() => {
  "use strict";
  const place = document.querySelector(".by-letter");
  if (!place) return;
  const form = place.querySelector("form");
  const said = place.querySelector(".names-said");
  const list = place.querySelector(".names-found");
  const letters = place.querySelector(".letters");
  const more = place.querySelector(".more-of");
  const cards = document.querySelector(".author-cards");
  const every = cards && [...cards.children];
  const { home } = document.body.dataset;
  const MOST = 100;
  let most = MOST;
  const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  // A line's first words are its name; the number after it, how many it has.
  const lines = [...letters.querySelectorAll("li")].map((line) => ({
    line, key: line.firstElementChild.textContent.toLowerCase(), many: line.querySelector("small"), all: line.querySelector("small")?.textContent,
    words: ` ${plain(`${line.textContent} ${line.dataset.find ?? ""}`).replace(/[\s._-]+/g, " ")}`,
  }));
  const tiles = [...letters.querySelectorAll("details")].map((tile) => ({ tile, count: tile.querySelector("summary small"), all: tile.querySelector("summary small").textContent,
    lines: lines.filter(({ line }) => tile.contains(line)) }));

  // What is for one device comes when it is chosen (authors/<console>.json): how many each has for it, and its cards.
  const read = () => ({ console: form.elements.console?.value ?? "", q: form.elements.q.value.trim() });
  let shown = "";
  const only = async (console) => {
    if (console === shown) return;
    const [found, words] = console ? await Promise.all([window.once.read(`${place.dataset.facts}${console}.json`), window.once.read(`${home}words.json`)]) : [];
    for (const one of lines) {
      one.here = found ? found.authors[one.key] ?? 0 : 1;
      one.line.hidden = !one.here;
      if (one.many) one.many.textContent = found ? window.once.number(one.here) : one.all;
    }
    for (const { tile, count, all, lines: own } of tiles) {
      const here = own.filter((one) => one.here).length;
      tile.hidden = !here;
      count.textContent = found ? window.once.number(here) : all;
    }
    if (cards) {
      cards.replaceChildren(...(found ? window.once.made(window.once.told(found.cards, words)).children : every));
      cards.closest("section").hidden = !cards.children.length;
    }
    shown = console;
  };

  // Shows what is asked, once what it takes is here; only the last thing asked. Without the network, every device again.
  let asked = 0;
  async function update() {
    const mine = ++asked;
    try { await only(read().console); } catch { form.querySelector('input[name="console"][value=""]').checked = true; await only(""); }
    if (mine === asked) show();
    return mine === asked;
  }

  function show() {
    const now = read();
    const words = plain(now.q).split(/[\s._-]+/).filter(Boolean);
    const found = lines.filter((one) => one.here !== 0 && words.every((word) => one.words.includes(word)));
    const first = ({ words: own }) => Number(!words.every((word) => own.includes(` ${word}`)));
    found.sort((a, b) => first(a) - first(b));
    list.replaceChildren(...(words.length ? found.slice(0, most).map(({ line }) => line.cloneNode(true)) : []));
    said.textContent = !words.length && !now.console ? "" : found.length ? said.dataset.found.replace("{n}", window.once.number(found.length)) : said.dataset.none;
    list.hidden = !words.length || !found.length;
    more.hidden = list.hidden || found.length <= most;
    letters.hidden = words.length > 0;
    form.elements.q.dataset.audienceFound = found.length;
    // The address says what is shown, to share it or come back to it.
    const query = new URLSearchParams(Object.entries(now).filter(([, value]) => value));
    history.replaceState(history.state, "", location.pathname + (query.size ? `?${query}` : "") + location.hash);
  }

  form.hidden = false;
  form.addEventListener("input", () => { most = MOST; update(); });
  form.addEventListener("change", (event) => { if (event.target.name === "console") window.borealeCount?.("filter", `console=${event.target.value}`); });
  // Enter opens the only one there is.
  form.addEventListener("submit", (event) => { event.preventDefault(); if (list.children.length === 1) list.querySelector("a").click(); });
  more.querySelector("button").addEventListener("click", () => {
    const next = list.children.length;
    most = Infinity;
    window.borealeCount?.("more", "names");
    show();
    list.children[next]?.querySelector("a")?.focus();
  });
  const query = new URLSearchParams(location.search);
  if (query.get("q") && !form.elements.q.value) form.elements.q.value = query.get("q");
  const chosen = form.querySelector(`input[name="console"][value="${CSS.escape(query.get("console") ?? "")}"]`);
  if (chosen) {
    chosen.checked = true;
    // In sight in its row, which a phone scrolls.
    const row = chosen.closest(".devices-row"), mark = chosen.parentElement;
    row.scrollLeft = mark.offsetLeft - (row.clientWidth - mark.offsetWidth) / 2;
  }
  if (Object.values(read()).some(Boolean)) update();
})();
