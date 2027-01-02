// The campers page (site/README.md, "Campers"): who asked to be named, read from the branch `works` when the
// page is looked at, in alphabetical order, with no count. Nothing is said of who is there until it is read.
(() => {
  "use strict";
  const KINDS = ["tested", "proposed", "corrected", "collections"];
  const part = document.querySelector(".cp");
  if (!part) return;
  const words = Object.fromEntries([...part.querySelector(".cp-words").content.querySelectorAll("[data-w]")].map((one) => [one.dataset.w, one.textContent]));
  const make = (tag, name, ...inside) => {
    const one = document.createElement(tag);
    if (name) one.className = name;
    one.append(...inside);
    return one;
  };
  const way = (href, inside) => {
    const one = make("a", "", inside);
    one.href = href;
    one.rel = "noreferrer";
    return one;
  };
  const read = async (address) => {
    const answer = await fetch(address, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
    if (!answer.ok) throw new Error(answer.status);
    return answer.json();
  };

  const show = async () => {
    const file = await read(part.dataset.answers);
    if (file.schema !== 1) return;
    const people = Array.isArray(file.campers) ? file.campers : [];
    const found = part.querySelector(".cp-found");
    if (!people.length) {
      found.replaceChildren(make("div", "cp-none", part.querySelector(".cp-art").content.cloneNode(true), make("p", "", part.dataset.none)));
      return;
    }
    // {id: its name}, from the list of the repositories; a homebrew that left the catalogue is not linked.
    const names = new Map(Object.values((await read(part.dataset.names)).apps));
    const { home, sheets } = document.body.dataset;
    const things = (kind, ids) => ids.map((id) => {
      if (kind === "collections") return file.collections?.[id] ? way(`${home}collections/${encodeURIComponent(id)}/`, file.collections[id]) : null;
      return names.has(id) ? way(`${sheets}app/${encodeURIComponent(id)}/`, names.get(id)) : null;
    }).filter(Boolean);
    found.replaceChildren(make("ul", "cp-people", ...people.map((one) => {
      const login = String(one.login);
      const did = KINDS.flatMap((kind) => {
        const links = things(kind, one[kind] ?? []);
        return links.length ? [make("div", "cp-did", make("dt", "", words[kind]), make("dd", "", ...links))] : [];
      });
      if (one.translated) did.push(make("div", "cp-did", make("dt", "", words.translated)));
      const initial = make("span", "cp-initial", login.slice(0, 1).toUpperCase());
      initial.setAttribute("aria-hidden", "true");
      return make("li", "cp-one", initial, make("div", "", make("h2", "", way(`https://github.com/${encodeURIComponent(login)}`, login)), make("dl", "", ...did)));
    })));
  };
  show().catch(() => { /* Out of reach: the page says how to appear, and no more. */ });
})();
