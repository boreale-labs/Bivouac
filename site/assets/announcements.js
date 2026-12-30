// The announcements (site/README.md, "Announcements"), read from the branch `announcements` when the page is looked
// at. Nothing shows while there is none. The home page shows the latest one while it is recent; the news show them
// all, each with its reactions and replies in giscus's frame (talk.js), opened when asked for.
(() => {
  "use strict";
  const RECENT = 30 * 24 * 3600 * 1000;      // how long the home page shows one
  const TAGS = ["p", "ul", "ol", "li", "strong", "em", "del", "code", "pre", "blockquote", "br", "a", "h3", "h4"];
  const OURS = /^https:\/\/(([a-z0-9-]+\.)*boreale\.dev|github\.com\/(boreale-labs|JigSawFr))([/?#]|$)/i;

  // What is shown of a file: its announcements, the latest first; none for a file of another shape.
  const posts = (file) => (file?.schema === 1 && Array.isArray(file.posts) ? file.posts : [])
    .filter((one) => Number.isInteger(one?.number) && typeof one.title === "string" && String(one.url).startsWith("https://github.com/") && !Number.isNaN(Date.parse(one.at)))
    .sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
  const recent = (one, now) => now - Date.parse(one.at) <= RECENT;
  globalThis.announcements = { posts, recent };
  if (typeof document === "undefined") return;

  const make = (tag, name, ...inside) => {
    const one = document.createElement(tag);
    if (name) one.className = name;
    one.append(...inside.filter((child) => child !== null && child !== ""));
    return one;
  };
  const way = (address, name, ...inside) => {
    const one = make("a", name, ...inside);
    one.href = address;
    if (OURS.test(address)) one.referrerPolicy = "strict-origin";
    else one.rel = "noreferrer";
    return one;
  };
  // Only these tags and https links are ever made, whatever the file holds.
  const drawn = (nodes) => (Array.isArray(nodes) ? nodes : []).flatMap((node) => {
    if (typeof node === "string") return [node];
    const [tag, inside, address] = Array.isArray(node) ? node : [];
    if (!TAGS.includes(tag)) return drawn(inside);
    if (tag !== "a") return [make(tag, "", ...drawn(inside))];
    return String(address).startsWith("https://") ? [way(address, "", ...drawn(inside))] : drawn(inside);
  });

  const lang = document.documentElement.lang || "en";
  const wordsOf = (part) => Object.fromEntries([...part.querySelector(".ann-words").content.querySelectorAll("[data-w]")].map((one) => [one.dataset.w, one.textContent]));
  const dated = (one, words) => {
    const time = make("time", "", new Date(one.at).toLocaleDateString(lang, { dateStyle: "long" }));
    time.dateTime = one.at.slice(0, 10);
    return make("p", "ann-when", time, lang.startsWith("en") ? null : make("span", "", words.english));
  };
  // What an announcement says is written in English, whatever the page's language.
  const english = (element) => Object.assign(element, { lang: "en" });

  const card = (part, list) => {
    const [one] = list;
    if (!recent(one, Date.now())) return false;
    const words = wordsOf(part);
    const first = (Array.isArray(one.body) ? one.body : []).find((node) => Array.isArray(node) && node[0] === "p");
    part.append(make("article", "ann-card", make("p", "ann-kind", words.one),
      make("h2", "", way(`${part.dataset.news}#announcement-${one.number}`, "", english(make("span", "", one.title)))), dated(one, words),
      first ? english(make("p", "ann-first", first[1].map(function plain(node) { return typeof node === "string" ? node : (node?.[1] ?? []).map(plain).join(""); }).join(""))) : null,
      way(`${part.dataset.news}#announcement-${one.number}`, "button", words.read)));
    // Our own page: a plain link.
    for (const link of part.querySelectorAll("a")) link.removeAttribute("rel");
    return true;
  };

  const all = (part, list, file) => {
    const words = wordsOf(part);
    const talk = (one, button, place) => {
      button.hidden = true;
      place.hidden = false;
      window.giscus?.(place, { repo: file.repo, category: file.name, categoryId: file.category, number: String(one.number), theme: "talk.css",
        anchor: `announcement-${one.number}`, title: one.title, down: words.down });
    };
    const article = (one) => {
      const place = make("div", "talk");
      place.hidden = true;
      const actions = make("div", "actions");
      if (file.repo && file.category) {
        const button = make("button", "button", words.talk);
        button.type = "button";
        button.addEventListener("click", () => talk(one, button, place));
        actions.append(button);
      }
      actions.append(way(one.url, "ann-there", words.github));
      const found = make("article", "ann-post", english(make("h3", "", one.title)), dated(one, words), english(make("div", "ann-body", ...drawn(one.body))), actions, place);
      found.id = `announcement-${one.number}`;
      return found;
    };
    const [first, ...others] = list;
    const inside = [article(first)];
    if (others.length) inside.push(make("details", "ann-older", make("summary", "", words.older), ...others.map(article)));
    part.querySelector(".ann-list").replaceChildren(...inside);
    return true;
  };

  const read = async (part) => {
    try {
      const answer = await fetch(part.dataset.feed, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
      if (!answer.ok) return;
      const file = await answer.json();
      const list = posts(file);
      if (!list.length) return;
      if (!(part.id === "announcement" ? card(part, list) : all(part, list, file))) return;
      part.hidden = false;
      const aimed = /^#announcement-\d+$/.test(location.hash) ? document.querySelector(location.hash) : null;
      if (aimed) {
        if (aimed.closest("details")) aimed.closest("details").open = true;
        aimed.scrollIntoView();
        // Back from signing in: the frame that was open comes back.
        if (window.giscusBack) aimed.querySelector(".actions button")?.click();
      }
    } catch { /* Out of reach: nothing shows. */ }
  };
  for (const part of document.querySelectorAll("#announcement, #announcements")) read(part);
})();
