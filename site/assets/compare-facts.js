// What is compared, and how (site/README.md, "Comparing"): the facts of a homebrew's file of api/1/ for one console,
// what sets several apart, and what stands between two of them. Nothing of the page is here, so that the tests run it
// (tests/test_compare.py). A fact nobody has read is null: it is told as unknown, and never counts for or against.

export const MOST = 3;
const ID = /^[a-z0-9-]{1,64}$/;
const GRAVITY = { security: 1, crash: 2, brick: 3 };
const REACHES = ["files", "running", "data", "storage"];
const LEVELS = ["valley", "trail", "ridge", "summit"];
const LEFT = ["archived", "unmaintained"];
const SYSTEM = 0x0100000000002000n;     // The console's own programs have the first numbers (tools/sheet_page.py).

// ---- The address: #switch=jksv,checkpoint, as a camp's link writes it. One console: the first that is known.
export const asked = (hash, consoles) => {
  for (const [console, names] of new URLSearchParams(hash.replace(/^#/, ""))) {
    if (!consoles.includes(console)) continue;
    const ids = [...new Set(names.split(","))].filter((id) => ID.test(id)).slice(0, MOST);
    if (ids.length) return { console, ids };
  }
  return { console: "", ids: [] };
};
export const address = (console, ids) => (ids.length ? `#${console}=${ids.join(",")}` : "");

// ---- One homebrew, for a console; null when it has no file for it.
export const facts = (app, console, marked, downloads = null) => {
  const file = app.files.find((one) => one.console === console);
  if (!file) return null;
  const rules = Object.fromEntries((app.quality?.rules ?? []).map((one) => [one.id, one]));
  const status = (rule) => rules[rule]?.status ?? "unknown";
  const inside = file.inside ?? null;
  const risks = app.risks ? app.risks.filter(({ kind }) => kind in GRAVITY) : null;
  const level = LEVELS.indexOf(app.quality?.level);
  const state = app.upkeep?.state;
  // What stops it is an answer nobody has, never a rule it does not follow: its level could be higher.
  const next = Object.values(rules).filter((one) => one.level === LEVELS[level + 1]);
  const open = next.some((one) => one.status === "unknown") && !next.some((one) => one.status === "missing");
  const given = rules.answers?.value?.split("/").map(Number);
  return {
    id: app.id, name: app.name, summary: app.summary, category: app.category, icon: app.pictures?.icon?.file ?? null,
    risks, gravity: risks && Math.max(0, ...risks.map(({ kind }) => GRAVITY[kind])) * 10 + new Set(risks.map(({ kind }) => kind)).size,
    changes: app.touches?.changes ? [...new Set(app.touches.changes.map(({ what }) => what))] : null,
    reach: app.touches?.changes && REACHES.includes(app.touches.reach) ? REACHES.indexOf(app.touches.reach) : null,
    level: level < 0 ? null : level, open: level >= 0 && open, status,
    state: state && state !== "unknown" ? state : null,
    version: file.version, date: file.date, early: Boolean(file.prerelease), changed: rules.tended?.value ?? null,
    // null: not known. Nobody asked anything: {asked: 0}.
    answers: status("answers") === "exempt" ? { asked: 0, given: 0 } : given?.length === 2 ? { given: given[0], asked: given[1] } : null,
    system: marked ? { "up-to-date": "up", "may-crash": "risk" }[file.status] ?? null : null,
    kind: marked ? null : file.kind ?? null,
    firmware: file.firmware?.min || file.firmware?.max ? { min: file.firmware.min ?? "", max: file.firmware.max ?? "" } : null,
    needs: (app.links?.needs ?? []).map(({ any }) => any), wants: app.needs ?? "",
    background: !marked || !inside?.modules ? null : !inside.modules.length ? "none" : inside.modules.some(({ boot }) => boot) ? "boot"
      : inside.modules.some(({ id }) => BigInt(`0x${id}`) < SYSTEM) ? "replaces" : "background",
    size: file.size ?? null, unpacked: inside?.unpacked ?? null,
    features: app.features?.length ? app.features : null, languages: inside?.languages?.length ? inside.languages : null,
    downloads, licence: app.repository.license ?? "",
    links: app.links ?? {},
  };
};

// ---- What sets them apart, in the order it matters: the risks, then what it changes, its level, its upkeep, its file.
// The smallest value is the best. One that is unknown is named as such: it could be better or worse.
const left = (one) => (one.state ? Number(LEFT.includes(one.state)) : null);
const CRITERIA = {
  risk: (one) => one.gravity,
  reach: (one) => one.reach,
  level: (one) => (one.level === null ? null : -one.level),
  upkeep: left,
  system: (one) => (one.system ? Number(one.system === "risk") : null),
  size: (one) => one.size,
};
export const apart = (all) => Object.entries(CRITERIA).flatMap(([key, of]) => {
  const values = all.map(of);
  const known = values.filter((value) => value !== null);
  const [least, most] = [Math.min(...known), Math.max(...known)];
  // A size within a tenth is the same one, for who chooses.
  if (known.length < 2 || least === most || (key === "size" && most <= least * 1.1)) return [];
  const best = all.filter((_, at) => values[at] !== null && (key === "size" ? values[at] <= least * 1.1 : values[at] === least));
  return best.length === all.length ? [] : [{ key, best, unknown: all.filter((one, at) => values[at] === null || (key === "level" && one.open && !best.includes(one))) }];
});

// ---- Between them: two that cannot stay together, and one its author names in the place of another.
export const between = (all) => all.flatMap((one, at) => [
  ...all.slice(at + 1).filter((other) => [[one, other], [other, one]].some(([a, b]) => (a.links.conflicts ?? []).some(({ id }) => id === b.id)))
    .map((other) => {
      const same = [...(one.links.conflicts ?? []).filter(({ id }) => id === other.id), ...(other.links.conflicts ?? []).filter(({ id }) => id === one.id)].some((link) => link.same_module);
      return { kind: same ? "clash" : "apart", one, other };
    }),
  ...all.filter((other) => (one.links.replacements ?? []).some(({ id, how }) => id === other.id && how === "successor")).map((other) => ({ kind: "after", one, other })),
]);
