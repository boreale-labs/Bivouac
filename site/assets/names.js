// Many names by letter (tools/site_parts.py, by_letter): a field that finds one, by the start of any of its words first, and
// the orders they can be put in (sorts_of). The address says what is asked, as a console's list does.
(() => {
  "use strict";
  const place = document.querySelector(".by-letter");
  if (!place) return;
  const form = place.querySelector("form");
  const said = place.querySelector(".names-said");
  const list = place.querySelector(".names-found");
  const letters = place.querySelector(".letters");
  const more = place.querySelector(".more-of");
  const sort = form.elements.sort;
  const title = sort && place.closest("section")?.querySelector("h2[data-sorted]");
  const used = title?.textContent;
  const { home, lang } = document.body.dataset;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const MOST = 100;
  let most = MOST;
  const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  // A line's first words are its name; the number after it, how many it has: one when it says none.
  const lines = [...letters.querySelectorAll("li")].map((line, index) => ({
    line, index, key: line.firstElementChild.textContent.toLowerCase(), most: Number(line.querySelector("small")?.textContent ?? 1),
    words: ` ${plain(`${line.textContent} ${line.dataset.find ?? ""}`).replace(/[\s._-]+/g, " ")}`,
  }));

  // What the other orders go by comes when one is asked for (authors/facts.json: the points, the day of the latest file).
  let facts = null;
  const load = async (order) => {
    if (!order || order === "most" || facts) return;
    const [found, words] = await Promise.all([window.once.read(sort.dataset.facts), window.once.read(`${home}words.json`)]);
    for (const one of lines) [one.popularity = 0, one.date = ""] = found.authors[one.key] ?? [];
    facts = words;
  };
  // A day as the site writes it, and as people say it when it is close (site.js).
  const near = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  const today = Date.parse(new Date().toISOString().slice(0, 10));
  const day = (written) => {
    const time = document.createElement("time"), days = Math.round((today - Date.parse(written)) / 864e5);
    time.dateTime = written;
    time.textContent = window.once.told(`\u0091@${written}\u0094`, facts);
    if (days >= 0 && days <= 13) [time.title, time.textContent] = [time.textContent, near.format(-days, "day")];
    return time;
  };
  const orders = {
    popularity: (a, b) => b.popularity - a.popularity || a.index - b.index,
    most: (a, b) => b.most - a.most || a.index - b.index,
    date: (a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.index - b.index),
  };
  const copy = ({ line, date }, order) => {
    const made = line.cloneNode(true);
    if (order === "date" && date) made.append(day(date));
    return made;
  };

  const read = () => ({ q: form.elements.q.value.trim(), sort: sort?.value ?? "" });
  // Shows what is asked, once what it takes is here; only the last thing asked. Without the network, from A to Z again.
  let asked = 0;
  async function update(smooth = false) {
    const mine = ++asked;
    try { await load(read().sort); } catch { sort.value = ""; }
    if (mine !== asked) return false;
    if (smooth && document.startViewTransition && !still.matches) document.startViewTransition(show); else show();
    return true;
  }

  function show() {
    const now = read();
    const words = plain(now.q).split(/[\s._-]+/).filter(Boolean);
    const found = lines.filter((one) => words.every((word) => one.words.includes(word)));
    const first = ({ words: own }) => Number(!words.every((word) => own.includes(` ${word}`)));
    found.sort(orders[now.sort] ?? ((a, b) => first(a) - first(b)));
    const listed = words.length > 0 || Boolean(now.sort);
    list.replaceChildren(...(listed ? found.slice(0, most).map((one) => copy(one, now.sort)) : []));
    list.classList.toggle("ranked", Boolean(now.sort));
    said.textContent = !listed ? "" : found.length ? said.dataset.found.replace("{n}", window.once.number(found.length)) : said.dataset.none;
    list.hidden = !listed || !found.length;
    more.hidden = list.hidden || found.length <= most;
    letters.hidden = listed;
    if (title) title.textContent = now.sort ? title.dataset.sorted : used;
    form.elements.q.dataset.audienceFound = found.length;
    // The address says what is shown, to share it or come back to it.
    const query = new URLSearchParams(Object.entries(now).filter(([, value]) => value));
    history.replaceState(history.state, "", location.pathname + (query.size ? `?${query}` : "") + location.hash);
  }

  form.hidden = false;
  form.addEventListener("input", (event) => { most = MOST; update(event.target === sort); });
  // Enter opens the only one there is.
  form.addEventListener("submit", (event) => { event.preventDefault(); if (list.children.length === 1) list.querySelector("a").click(); });
  more.querySelector("button").addEventListener("click", async () => {
    const next = list.children.length;
    most = Infinity;
    window.borealeCount?.("more", "names");
    if (await update()) list.children[next]?.querySelector("a")?.focus();
  });
  const query = new URLSearchParams(location.search);
  if (query.get("q") && !form.elements.q.value) form.elements.q.value = query.get("q");
  if (sort && [...sort.options].some((one) => one.value === query.get("sort"))) sort.value = query.get("sort");
  if (Object.values(read()).some(Boolean)) update();
})();
