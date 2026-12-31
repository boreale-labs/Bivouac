// The backup's part of the camp's page (site/README.md, "Backup"). Loaded by that page only; camp.js runs the
// exchanges (window.camp.backup) and says what each gave.
import { state } from "./backup.js";

const section = document.querySelector("#backup");
const one = (selector) => section.querySelector(selector);
const words = JSON.parse(section.dataset.words);
const { lang, kept } = document.body.dataset;
const said = one("#backup-said");
const field = one("#backup-token");
let error = "";
let busy = false;

const draw = () => {
  const camp = window.camp?.camp;
  section.hidden = !window.camp?.usable || !camp || camp.visiting || Boolean(kept);
  if (section.hidden) return;
  const known = state();
  const on = Boolean(known?.token);
  one('[data-when="off"]').hidden = on;
  one('[data-when="on"]').hidden = !on;
  if (on) one("#backup-see").href = known.url;
  const why = error || known?.error;
  const last = on && known.at
    ? words.camp_save_on.replace("{date}", new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short" }).format(new Date(known.at))).replace("{n}", window.camp.keys().length)
    : "";
  const text = busy ? words.camp_save_wait : [why && words[`camp_save_err_${why}`], last].filter(Boolean).join(" ");
  // Said again only when it changes, for those who listen to the page.
  if (said.textContent !== text) said.textContent = text;
  said.classList.toggle("wrong", Boolean(why) && !busy);
  for (const button of section.querySelectorAll("button")) button.disabled = busy;
};

const run = async (what, ...given) => {
  busy = true;
  error = "";
  draw();
  try {
    const done = await window.camp.backup(what, ...given);
    error = done.error ?? "";
    if (what === "connect" && !done.error) field.value = "";
  } catch {
    error = "later";
  }
  busy = false;
  draw();
};

const connect = () => { const token = field.value.trim(); if (token) run("connect", token); else field.focus(); };
one("#backup-on").addEventListener("click", connect);
field.addEventListener("keydown", (event) => { if (event.key === "Enter") connect(); });
one("#backup-off").addEventListener("click", () => run("disconnect"));
// Two presses to delete, the second within a few seconds: no dialog stands in the page's way.
const erase = one("#backup-erase");
const label = erase.textContent;
let armed = 0;
const calm = () => { clearTimeout(armed); armed = 0; erase.textContent = label; };
erase.addEventListener("click", () => {
  if (armed) { calm(); run("erase"); return; }
  erase.textContent = words.camp_save_erase_sure;
  armed = setTimeout(calm, 5000);
});

document.addEventListener("camp", draw);
// What an exchange of camp.js's own met is in the state.
document.addEventListener("backup", draw);
draw();
