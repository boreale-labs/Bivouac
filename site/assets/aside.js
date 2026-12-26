// The companions and the lab (tools/aside_page.py): the choice of a device and of a need, kept in the address, and the
// project an address names, opened. Without this script each device still shows its projects, a few at first.
(() => {
  "use strict";
  const STEP = 12;
  const form = document.querySelector(".aside-filters");
  const groups = document.querySelector(".aside-all");
  // On a page with no choice to make (the Steam Deck's plugins for one purpose), only that.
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
  // Each project's place among its device's, to go back to.
  const all = [...groups.querySelectorAll(".aside")].map((row) => ({ row, into: row.parentElement, consoles: row.dataset.for.split(" "), need: row.dataset.need }));
  const chips = [...form.querySelectorAll(".chip")].map((chip) => ({ chip, value: chip.querySelector("input").value, count: chip.querySelector("small") }));
  let most = STEP;

  const show = () => {
    const console = form.elements.console.value, need = form.elements.category?.value ?? "";
    const here = all.filter((one) => !console || one.consoles.includes(console));
    const matching = here.filter((one) => !need || one.need === need);
    const asked = Boolean(console || need);
    groups.hidden = asked;
    found.hidden = !asked;
    found.classList.toggle("of-one", Boolean(console));
    if (asked) list.replaceChildren(...matching.slice(0, most).map((one) => one.row));
    else for (const one of all) one.into.append(one.row);
    more.hidden = matching.length <= most;
    none.hidden = Boolean(matching.length);
    for (const { chip, value, count } of chips) {
      const number = here.filter((one) => !value || one.need === value).length;
      count.textContent = number;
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
  const named = () => {
    const row = location.hash && all.find((one) => one.row.id === decodeURIComponent(location.hash.slice(1)))?.row;
    if (!row) return;
    if (!row.isConnected) { choose("console", ""); choose("category", ""); show(); }
    for (let one = row.closest("details"); one; one = one.parentElement.closest("details")) one.open = true;
    row.querySelector("details").open = true;
    row.scrollIntoView({ block: "center", behavior: "instant" });
  };

  const query = new URLSearchParams(location.search);
  choose("console", query.get("console") ?? "");
  choose("category", query.get("category") ?? "");
  form.hidden = false;
  show();
  inSight();
  named();
  addEventListener("hashchange", named);
  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("change", () => { most = STEP; show(); });
  more.querySelector("button").addEventListener("click", () => {
    const next = list.children.length;
    most = Infinity;
    show();
    list.children[next]?.querySelector("summary").focus();
  });
  none.querySelector("button").addEventListener("click", () => {
    choose("console", "");
    choose("category", "");
    show();
    form.querySelector("input:checked").focus();
  });
})();
