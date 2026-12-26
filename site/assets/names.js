// Many names by letter (tools/site_parts.py, by_letter): a field that finds one, by the start of any of its words first.
(() => {
  "use strict";
  const place = document.querySelector(".by-letter");
  if (!place) return;
  const form = place.querySelector("form");
  const said = place.querySelector(".names-said");
  const list = place.querySelector(".names-found");
  const letters = place.querySelector(".letters");
  const MOST = 100;
  const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const lines = [...letters.querySelectorAll("li")].map((line) => ({ line, words: ` ${plain(`${line.textContent} ${line.dataset.find ?? ""}`).replace(/[\s._-]+/g, " ")}` }));
  const show = () => {
    const asked = plain(form.elements.q.value).split(/[\s._-]+/).filter(Boolean);
    const found = lines.filter(({ words }) => asked.every((word) => words.includes(word)));
    const first = ({ words }) => Number(!asked.every((word) => words.includes(` ${word}`)));
    found.sort((a, b) => first(a) - first(b));
    list.replaceChildren(...(asked.length ? found.slice(0, MOST).map(({ line }) => line.cloneNode(true)) : []));
    said.textContent = !asked.length ? "" : found.length ? said.dataset.found.replace("{n}", window.once.number(found.length)) : said.dataset.none;
    list.hidden = !asked.length || !found.length;
    letters.hidden = asked.length > 0;
    form.elements.q.dataset.audienceFound = found.length;
  };
  form.hidden = false;
  form.addEventListener("input", show);
  // Enter opens the only one there is.
  form.addEventListener("submit", (event) => { event.preventDefault(); if (list.children.length === 1) list.querySelector("a").click(); });
  if (form.elements.q.value) show();
})();
