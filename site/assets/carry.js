// The camp taken along (site/README.md, "Without internet"): its QR code, a link pasted back, the console that waits for
// it, the copy this device keeps. Loaded by the camp's page only; camp.js says what the camp holds.
import { camps, pasted, waiting, written } from "./camp-link.js";
import { measure } from "./offline.js";
import { path, squares } from "./qr.js";

const one = (selector, inside = document) => inside.querySelector(selector);
const carry = one("#carry");
const words = JSON.parse(carry.dataset.words);
const { lang, kept } = document.body.dataset;
const consoles = [...document.querySelectorAll('[name="camp-console"]')].map(({ value }) => value);
// {address, visiting}, once camp.js has drawn it.
const drawnCamp = () => window.camp?.camp ?? { address: "", visiting: false };

// ---- The QR code: the same address as the link's, read by any phone.
const show = one("#qr-show");
const place = one("#qr");
const drawn = () => {
  const camp = drawnCamp();
  const open = show.getAttribute("aria-expanded") === "true";
  place.hidden = !open;
  show.textContent = open ? words.camp_qr_hide : words.camp_qr;
  if (!open || place.dataset.of === camp.address) return;
  place.dataset.of = camp.address;
  place.querySelector(":is(svg, p)")?.remove();
  const code = squares(camp.address);
  place.classList.toggle("none", !code);
  if (!code) { place.prepend(Object.assign(document.createElement("p"), { textContent: words.camp_qr_long })); return; }
  const { side, line } = path(code);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${side} ${side}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", words.camp_qr);
  svg.setAttribute("shape-rendering", "crispEdges");
  const squaresLine = document.createElementNS(svg.namespaceURI, "path");
  squaresLine.setAttribute("d", line);
  svg.append(squaresLine);
  place.prepend(svg);
};
show.addEventListener("click", () => {
  show.setAttribute("aria-expanded", String(show.getAttribute("aria-expanded") !== "true"));
  drawn();
  if (!place.hidden) place.scrollIntoView({ block: "nearest" });
});

// ---- A camp's link, pasted: a new address, an app just installed, or a camp found again.
const bring = one(".bring");
bring.addEventListener("submit", (event) => {
  event.preventDefault();
  const field = one("input", bring);
  const found = pasted(field.value, consoles);
  one("#bring-said").textContent = found ? "" : words.camp_bring_wrong;
  field.toggleAttribute("aria-invalid", !found);
  if (!found) { field.focus(); return; }
  field.value = "";
  location.hash = found;
  scrollTo({ top: 0 });
});

// ---- A console that waits for the camp showed a code: the list goes to it, on the visitor's network, when they press.
const send = () => {
  const camp = drawnCamp();
  const part = one("#to-console");
  const asked = new URLSearchParams(location.hash.slice(1)).has("to");
  part.hidden = !asked || camp.visiting || !camp.address;
  if (part.hidden) return;
  const to = waiting(location.hash);
  const link = one("a", part);
  const holds = written(camps(new URL(camp.address || location.href).hash, consoles));
  one("p", part).textContent = !to ? words.camp_to_wrong : holds ? words.camp_to_text.replace("{address}", to.host) : words.camp_to_empty;
  link.hidden = !to || !holds;
  if (to && holds) link.href = `${to.address}?${holds}`;
};

document.addEventListener("camp", () => { drawn(); send(); });
addEventListener("hashchange", send);
send();

// ---- The copy that opens without internet.
const said = one(".kept-said");
const weighed = async (date) => {
  const { size, sheets } = await measure();
  const day = new Intl.DateTimeFormat(lang, { dateStyle: "long", timeZone: "UTC" }).format(new Date(date));
  const weight = new Intl.NumberFormat(lang, { style: "unit", unit: size < 1e6 ? "kilobyte" : "megabyte", maximumFractionDigits: size < 1e6 ? 0 : 1 }).format(size / (size < 1e6 ? 1e3 : 1e6));
  said.textContent = words.camp_offline_ready.replace("{date}", day).replace("{n}", sheets).replace("{size}", weight);
};
const status = (date) => (date ? weighed(date) : Promise.reject()).catch(() => { said.textContent = words.camp_offline_not; });
document.addEventListener("kept", () => status(window.camp.kept));
if (kept || window.camp?.kept !== undefined) status(kept || window.camp.kept);
else if (!("serviceWorker" in navigator && "caches" in window)) status(null);

// ---- As an app: the browser's own offer when it makes one, Safari's way in words.
const install = one(".install");
addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  install.hidden = false;
  one("button", install).onclick = async () => { event.prompt(); await event.userChoice; install.hidden = true; };
});
one(".install-ios").hidden = !(navigator.standalone === false && navigator.maxTouchPoints > 0);
