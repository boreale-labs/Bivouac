// The companions and the lab (tools/aside_page.py): the choice of a device and of a need, kept in the address, and the
// project an address names, opened. The companions' page has only a few of each device: the others are read on their
// device's page when a choice asks for them. Without this script each device still leads there.
(() => {
  "use strict";
  const STEP = 12;
  const form = document.querySelector(".aside-filters");
  const groups = document.querySelector(".aside-all");
  // On a page with no choice to make (one device's companions, the Steam Deck's plugins for one purpose), only that.
  if (!form) {
    const open = () => {
      const row = document.getElementById(decodeURIComponent(location.hash.slice(1)));
      if (!row?.matches(".aside")) return;
      row.querySelector("details").open = true;
      row.scrollIntoView({ block: "center", behavior: "instant" });
    };
    open();
    addEventListener("hashchange", open);
    return;
  }
  const found = document.querySelector(".aside-found");
  const list = found.querySelector(".asides");
  const more = found.querySelector(".more-of");
  const none = found.querySelector(".none");
  const counts = JSON.parse(form.dataset.counts);
  const apart = "apart" in form.dataset;
  // Each project's place among its device's, to go back to: none for one read on another page.
  const known = (row, into) => ({ row, into, consoles: row.dataset.for.split(" "), need: row.dataset.need, stars: Number(row.dataset.stars) });
  const all = [...groups.querySelectorAll(".aside")].map((row) => known(row, row.parentElement));
  const read = new Map();
  // One device's page, once: what it has that this one does not, its addresses made whole.
  const fetched = async (console) => {
    const answer = await fetch(`${console}/`);
    if (!answer.ok) throw new Error(answer.status);
    const page = new DOMParser().parseFromString(await answer.text(), "text/html");
    for (const row of page.querySelectorAll(".aside")) {
      if (all.some((one) => one.row.id === row.id)) continue;
      for (const link of row.querySelectorAll("a[href]")) link.href = new URL(link.getAttribute("href"), answer.url).href;
      all.push(known(document.adoptNode(row), null));
    }
  };
  // Every project of a device, or of them all. One that does not come leaves those already here.
  const ready = (console) => Promise.allSettled((!apart ? [] : console ? [console] : Object.keys(counts).filter(Boolean)).map((one) => {
    if (!read.has(one)) read.set(one, fetched(one).catch((error) => { read.delete(one); throw error; }));
    return read.get(one);
  }));
  const chips = [...form.querySelectorAll(".chip")].map((chip) => ({ chip, value: chip.querySelector("input").value, count: chip.querySelector("small") }));
  let most = STEP, turn = 0;

  const show = async () => {
    const console = form.elements.console.value, need = form.elements.category?.value ?? "";
    const asked = Boolean(console || need), mine = ++turn;
    if (asked) await ready(console);
    if (mine !== turn) return;      // Another choice was made meanwhile.
    const matching = all.filter((one) => (!console || one.consoles.includes(console)) && (!need || one.need === need)).sort((one, other) => other.stars - one.stars);
    groups.hidden = asked;
    found.hidden = !asked;
    found.classList.toggle("of-one", Boolean(console));
    if (asked) list.replaceChildren(...matching.slice(0, most).map((one) => one.row));
    else for (const { row, into } of all) into ? into.append(row) : row.remove();
    more.hidden = matching.length <= most;
    none.hidden = Boolean(matching.length);
    for (const { chip, value, count } of chips) {
      const number = counts[console]?.[value] ?? 0;
      count.textContent = window.once.number(number);
      chip.classList.toggle("empty", !number);
    }
    const query = new URLSearchParams(Object.entries({ console, category: need }).filter(([, value]) => value));
    history.replaceState(history.state, "", location.pathname + (query.size ? `?${query}` : "") + location.hash);
  };
  const choose = (name, value) => {
    for (const input of form.querySelectorAll(`input[name="${name}"]`)) input.checked = input.value === value;
    if (!form.querySelector(`input[name="${name}"]:checked`)) for (const input of form.querySelectorAll(`input[name="${name}"][value=""]`)) input.checked = true;
  };
  const inSight = () => {
    for (const input of form.querySelectorAll("input:checked")) {
      const label = input.closest("label"), line = label.parentElement;
      line.scrollTo({ left: label.offsetLeft - (line.clientWidth - label.offsetWidth) / 2, behavior: "instant" });
    }
  };
  // The project an address names (a homebrew's sheet leads there), wherever it waits.
  const named = async () => {
    const name = decodeURIComponent(location.hash.slice(1)), find = () => all.find((one) => one.row.id === name);
    if (!name || document.getElementById(name)?.matches(":not(.aside)")) return;
    if (!find()) await ready("");
    const found = find(), row = found?.row;
    if (!row) return;
    if (!row.isConnected) {
      // One that waits on its device's page is shown among that device's.
      choose("console", found.into ? "" : found.consoles[0]);
      choose("category", "");
      if (!found.into) most = Infinity;
      await show();
    }
    for (let one = row.closest("details"); one; one = one.parentElement.closest("details")) one.open = true;
    row.querySelector("details").open = true;
    row.scrollIntoView({ block: "center", behavior: "instant" });
  };

  const query = new URLSearchParams(location.search);
  choose("console", query.get("console") ?? "");
  choose("category", query.get("category") ?? "");
  form.hidden = false;
  show().then(named);
  inSight();
  addEventListener("hashchange", named);
  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("change", () => { most = STEP; show(); });
  more.querySelector("button").addEventListener("click", async () => {
    const next = list.children.length;
    most = Infinity;
    await show();
    list.children[next]?.querySelector("summary").focus();
  });
  none.querySelector("button").addEventListener("click", async () => {
    choose("console", "");
    choose("category", "");
    await show();
    form.querySelector("input:checked").focus();
  });
})();
