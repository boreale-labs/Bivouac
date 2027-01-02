// The camps' gallery (site/README.md, "Camps"): on its page, the camps read from the branch `camps`; on the
// camp's own page, the part that publishes one, which only prefills GitHub's form. Nothing is sent from here.
(() => {
  "use strict";
  const ADDRESS = "https://raw.githubusercontent.com/boreale-labs/Bivouac/camps/camps.json";
  const EACH = 12;      // camps shown at a time
  const NAMED = 8;      // homebrews named on a camp, before it is opened
  const element = (name, css, text) => Object.assign(document.createElement(name), { className: css, ...(text === undefined ? {} : { textContent: text }) });
  const linkOf = (apps) => {
    const consoles = {};
    for (const [console, name] of apps) (consoles[console] ??= []).push(name);
    return Object.entries(consoles).map(([console, names]) => `${console}=${names.join(",")}`).join("&");
  };
  // A file of another shape shows nothing, and an entry that is not as expected is left out.
  const name = /^[a-z0-9-]+$/;
  const app = (one) => Array.isArray(one) && name.test(one[0]) && name.test(one[1]) && typeof one[2] === "string";
  const read = (file) => {
    if (file?.schema !== 1 || !Array.isArray(file.camps)) return null;
    const camps = file.camps.filter((camp) => typeof camp?.by === "string" && typeof camp.url === "string" && camp.url.startsWith("https://github.com/")
      && Array.isArray(camp.apps) && camp.apps.length && camp.apps.every(app));
    const preferred = Array.isArray(file.preferred) ? file.preferred.filter((one) => app(one) && Number.isInteger(one[3])) : [];
    return { camps, preferred };
  };
  globalThis.camps = { linkOf, read };
  if (typeof document === "undefined") return;

  // ---- On the camp's page.
  const publish = document.querySelector("#publish");
  if (publish) {
    const show = () => {
      const camp = window.camp?.camp;
      publish.hidden = !camp || camp.visiting || !camp.homes.length;
      if (publish.hidden) return;
      const few = Number(publish.dataset.few);
      const most = Number(publish.dataset.most);
      const homes = camp.homes.slice(0, most);
      publish.querySelector(".publish-apps").textContent = homes.map((home) => home.name).join(" · ");
      publish.querySelector(".publish-few").hidden = homes.length >= few;
      publish.querySelector(".publish-most").hidden = camp.homes.length <= most;
      const go = publish.querySelector(".publish-go");
      go.hidden = homes.length < few;
      go.href = `${publish.dataset.form}&camp=${encodeURIComponent(linkOf(homes.map((home) => home.key.split("@").reverse())))}`;
    };
    document.addEventListener("camp", show);
    show();
  }

  // ---- The gallery.
  const gallery = document.querySelector("#gallery");
  if (!gallery) return;
  const words = JSON.parse(gallery.dataset.words);
  const { home, sheets, lang } = document.body.dataset;
  const list = gallery.querySelector(".camp-gallery");
  const said = gallery.querySelector(".gallery-said");
  const more = gallery.querySelector(".actions button");
  const date = new Intl.DateTimeFormat(lang, { dateStyle: "long", timeZone: "UTC" });
  const sheet = (id, text) => {
    const link = element("a", "", text);
    link.href = `${sheets}app/${id}/`;
    return link;
  };
  const card = (camp) => {
    const item = element("li", "camp-card");
    const head = element("p", "camp-by");
    const who = element("a", "", camp.by);
    who.href = camp.url;
    who.rel = "noreferrer";
    const when = Number.isNaN(Date.parse(camp.at)) ? "" : date.format(new Date(camp.at));
    const consoles = [...new Set(camp.apps.map(([console]) => words.consoles[console] ?? console))];
    head.append(who, element("span", "", [words.count.replace("{n}", camp.apps.length), consoles.join(", "), when].filter(Boolean).join(" · ")));
    const names = element("ul", "camp-names");
    for (const [, id, title] of camp.apps.slice(0, NAMED)) {
      const one = document.createElement("li");
      one.append(sheet(id, title));
      names.append(one);
    }
    if (camp.apps.length > NAMED) names.append(element("li", "camp-more", words.more.replace("{n}", camp.apps.length - NAMED)));
    const open = element("a", "button small", words.see);
    open.href = `${home}camp/#${linkOf(camp.apps)}`;
    open.append(element("span", "sr", `: ${camp.by}`));
    item.append(head, names, open);
    return item;
  };
  let waiting = [];
  const next = () => {
    const shown = waiting.splice(0, EACH).map(card);
    list.append(...shown);
    more.hidden = !waiting.length;
    return shown;
  };
  more.addEventListener("click", () => next()[0]?.querySelector("a").focus());
  const draw = ({ camps, preferred }) => {
    waiting = [...camps];
    next();
    if (!camps.length) said.textContent = words.empty;
    const best = document.querySelector("#preferred");
    const ordered = best.querySelector("ol");
    for (const [, id, title, many] of preferred) {
      const item = document.createElement("li");
      item.append(sheet(id, title), element("span", "", ordered.dataset.in.replace("{n}", many)));
      ordered.append(item);
    }
    best.hidden = !preferred.length;
  };
  (async () => {
    let found = null;
    try {
      const answer = await fetch(ADDRESS, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
      // No file yet: nobody has published one.
      found = answer.status === 404 ? { camps: [], preferred: [] } : answer.ok ? read(await answer.json()) : null;
    } catch { found = null; }
    gallery.hidden = false;
    if (found) draw(found); else said.textContent = words.away;
  })();
})();
