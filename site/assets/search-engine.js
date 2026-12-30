// How the search finds (search.js shows it): no page, no network, so that the
// tests run it as it is (tests/test_search.py). Loaded when the search is first opened.

// Small words that say nothing of a need, in the languages that part their words.
const EMPTY = new Set(("a an the of for to on in with and or my your i want how from is it do can "
  + "le la les l un une des de du d au aux et ou mon ma mes pour sur dans avec je veux comment sans en qui que est "
  + "der die das ein eine einen den dem des und oder mein meine fur auf im mit ich wie von zu "
  + "el los las una unos y o mi mis para por con quiero como del al "
  + "il lo gli i di e un uno mio mia miei mie per con da voglio che del della "
  + "het een en of mijn voor op met ik van te naar "
  + "os as um uma meu minha meus minhas com quero no na nos nas do da dos das "
  + "и в на с для мои мой моя как из по не я к").split(" "));

const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ー]/u;
const LETTERS = { ß: "ss", œ: "oe", æ: "ae", ø: "o", ł: "l", đ: "d", ı: "i" };

/** A text without its accents, its capitals or its widths. */
export const plain = (text) => text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[ßœæøłđı]/g, (letter) => LETTERS[letter]);
const parts = (text) => plain(text).match(/[\p{L}\p{N}]+/gu) ?? [];
/** The other words a device is asked for with: the name on its box, or its maker's, more known than its system's; the PS TV is a PS Vita without a screen. */
const MAKERS = { deck: ["steam", "steamdeck", "decky", "valve", "plugin"], n3ds: ["3ds", "2ds"], nds: ["ds", "dsi"], gamecube: ["gc", "ngc", "cube", "nintendo"], ps2: ["playstation"], ps3: ["playstation"], psp: ["playstation", "portable"], vita: ["playstation", "psvita", "pstv"], xbox: ["original", "microsoft"], xbox360: ["xbox", "x360", "microsoft"], xboxone: ["xbox", "series", "microsoft"], webos: ["lg", "tv"], tizen: ["samsung", "tv"] };

/** A name's words, whole and as its capitals part them: MissionControl, PS5Upload, sys-clk. */
const named = (name) => {
  const whole = parts(name);
  return new Set([...whole, ...parts(name.replace(/(\p{Ll}|\p{N})(\p{Lu})/gu, "$1 $2")), ...(whole.length < 4 ? [whole.join("")] : [])]);
};

/** The changes from one word to the other, two letters swapped being one; more than `most` is only "more". */
export function apart(a, b, most) {
  if (Math.abs(a.length - b.length) > most) return most + 1;
  let before = [], last = Array.from({ length: b.length + 1 }, (_, at) => at);
  for (let i = 1; i <= a.length; i++) {
    const now = [i];
    let least = i;
    for (let j = 1; j <= b.length; j++) {
      now[j] = Math.min(last[j] + 1, now[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) now[j] = Math.min(now[j], before[j - 2] + 1);
      least = Math.min(least, now[j]);
    }
    if (least > most) return most + 1;
    [before, last] = [last, now];
  }
  return last[b.length];
}

// Where a word is found, the best place first: the name; what it is for; what else it does; the other words its need is asked with.
const NAME = 0, ABOUT = 1, MORE = 2, NEAR = 3;
// A word of a use (site/purposes/) the query says whole, "save manager", is worth a name; one it says in part, "save editor", is not.
const USE = 0, PART = 1;

/** What the search needs of search/index.json and search/<language>.json. */
export function prepare(facts, told) {
  const apps = facts.apps.map(([id, name, author, category, icon, consoles, grade, deep, reach, downloads, changes, uses, left, points = 0], at) => ({
    id, name, author, category, icon, consoles, grade, deep: Boolean(deep), reach, downloads, points, changes, uses, left: Boolean(left),
    summary: told.apps[at][0], features: told.apps[at][1], english: Boolean(told.apps[at][2]), plain: plain(name),
  }));
  // word: the homebrews it is in, each as place * 4 + its number of the kind above.
  const vocabulary = new Map();
  const add = (word, at, where) => { const found = vocabulary.get(word); if (found) found.push(at * 4 + where); else vocabulary.set(word, [at * 4 + where]); };
  // The same words come back in every text: each is cut once.
  const known = new Map();
  const cut = (text) => (text.toLowerCase().match(/[\p{L}\p{N}\p{M}]+/gu) ?? []).flatMap((word) => {
    let found = known.get(word);
    if (!found) known.set(word, found = parts(word));
    return found;
  });
  const inside = new Map();
  apps.forEach((app, at) => {
    for (const word of named(app.name)) add(word, at, NAME);
    const about = new Set([...named(app.author), ...cut(app.summary)]);
    for (const word of about) add(word, at, ABOUT);
    for (const word of new Set(cut(app.features.join(" ")))) if (!about.has(word)) add(word, at, MORE);
    for (const console of Object.keys(app.consoles)) for (const word of [console, ...(MAKERS[console] ?? [])]) add(word, at, ABOUT);
    for (const change of app.changes) for (const word of new Set(parts(told.changes[change]))) add(word, at, NEAR);
    inside.set(app.category, [...(inside.get(app.category) ?? []), at]);
  });
  // A category's words are its homebrews'.
  const near = Object.entries(told.needs).filter(([key]) => inside.has(key)).map(([key, [need, name, also]]) => ({ key, need, name, called: [plain(need), plain(name)], about: plain(`${need} ${name}`), more: plain(also) }));
  for (const { key, need, name, more } of near) {
    const about = new Set([...parts(need), ...parts(name)].filter((word) => !EMPTY.has(word)));
    const also = new Set(parts(more).filter((word) => !EMPTY.has(word) && !about.has(word)));
    for (const at of inside.get(key)) {
      for (const word of about) add(word, at, ABOUT);
      for (const word of also) add(word, at, NEAR);
    }
  }
  // Without spaces between its words, a text is looked into as it is.
  const spaced = !CJK.test(near.map((one) => one.need).join(""));
  const whole = spaced ? null : apps.map((app) => {
    const need = near.find((one) => one.key === app.category);
    return [app.plain, `${plain(app.summary)} ${need?.about ?? ""}`, plain(app.features.join(" ")), `${need?.more ?? ""} ${app.changes.map((change) => plain(told.changes[change])).join(" ")}`];
  });
  // What each use is asked for with, cut in words; and the homebrews of each, with the place it has in their sheet.
  const uses = (told.purposes ?? []).map((phrases) => phrases.map((phrase) => ({ plain: plain(phrase).replace(/\s+/g, ""), words: terms(phrase) })));
  return { apps, vocabulary, whole, uses, near, consoles: Object.keys(facts.consoles) };
}

/** What is asked, in words. "PS 5", "Switch 2", "3 DS", "Wii U", "Game Cube" and "Xbox 360" are one. */
export function terms(query) {
  const said = plain(query).replace(/\b(?:playstation|ps)\s*([2345])\b/g, "ps$1").replace(/\bgame\s+cube\b/g, "gamecube").replace(/\bswitch\s*2\b/g, "switch2").replace(/\b([23])\s+ds\b/g, "$1ds").replace(/\bwii\s+u\b/g, "wiiu").replace(/\bplaystation\s*portable\b/g, "psp").replace(/\b(?:original|og)\s*xbox\b/g, "xbox original").replace(/\bxbox\s*360\b/g, "xbox360").replace(/\bxbox\s*(?:one|series)\b(?:\s*[xs]\b)?/g, "xboxone").replace(/\b(?:playstation|ps)\s*vita\b/g, "vita").replace(/\b(?:playstation|ps)\s*tv\b/g, "pstv");
  const found = (said.match(/[\p{L}\p{N}]+/gu) ?? []).flatMap((word) => word.match(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ー]+|[^\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ー]+/gu));
  const useful = found.filter((word) => !EMPTY.has(word));
  return [...new Set(useful.length ? useful : found)];
}

/** For one word: the best place and the way it is found in each homebrew (the less, the better), and the index's words it stands for. */
function look(ready, term) {
  const best = new Map(), words = new Set();
  const keep = (at, cost) => { if (!(best.get(at) <= cost)) best.set(at, cost); };
  if (CJK.test(term)) {
    if (!ready.whole) return { best, words };
    const pairs = Array.from({ length: term.length - 1 }, (_, at) => term.slice(at, at + 2));
    ready.whole.forEach((texts, at) => texts.forEach((text, where) => { if (text.includes(term)) keep(at, where); }));
    if (best.size) words.add(term);
    else if (pairs.length > 1) {
      ready.whole.forEach((texts, at) => {
        const found = pairs.filter((pair) => texts.some((text) => text.includes(pair)));
        if (found.length >= pairs.length * 0.6) { keep(at, 6); for (const pair of found) words.add(pair); }
      });
    }
    return { best, words };
  }
  const take = (word, cost) => {
    words.add(word);
    for (const place of ready.vocabulary.get(word)) keep(place >> 2, (place & 3) + (typeof cost === "number" ? cost : cost(place & 3)));
  };
  for (const word of ready.vocabulary.keys()) {
    const more = word.length - term.length;
    // The word itself or another ending of it; then a longer one it begins, still being typed.
    if (word === term || (term.length > 3 && more > 0 && more < 3 && word.startsWith(term)) || (word.length > 3 && more < 0 && more > -3 && term.startsWith(word))) take(word, 0);
    else if (more > 0 && word.startsWith(term)) take(word, (where) => (where === NAME ? 0 : 0.5));
  }
  if (words.size || term.length < 3) return { best, words };
  // Nothing starts so: inside a word, or with a slip of the finger.
  const most = term.length > 7 ? 2 : term.length > 3 ? 1 : 0;
  for (const word of ready.vocabulary.keys()) {
    if (word.includes(term)) { take(word, 2); continue; }
    if (!most || word.length < 3) continue;
    let far = apart(term, word, most);
    if (far > most && term.length > 4 && word.length > term.length) far = apart(term, word.slice(0, term.length), 1) > 1 ? far : 1;
    if (far <= most) take(word, 1 + 2 * far);
  }
  return { best, words };
}

/** Whether a word asked is one of a use's: itself, another ending of it, or its beginning, still being typed. */
const same = (term, word) => term === word || (term.length > 2 && word.startsWith(term)) || (word.length > 3 && term.length - word.length < 3 && term.startsWith(word));

/** For each word asked, the uses it is asked for with: {use: USE or PART}. */
function used(ready, asked) {
  return asked.map((term) => {
    const found = new Map();
    let longest = 0;
    ready.uses.forEach((phrases, use) => {
      for (const { plain: whole, words } of phrases) {
        // Without spaces, one word asked may hold several: the longest use it says is the one meant.
        const cjk = CJK.test(term) && CJK.test(whole), inside = cjk && (term === whole || (whole.length > 1 && term.includes(whole)));
        if (cjk ? !(inside || (term.length > 1 && whole.includes(term))) : !words.some((word) => same(term, word))) continue;
        if (inside && whole.length > longest) { longest = whole.length; for (const one of found.keys()) found.set(one, PART); }
        const said = cjk ? inside && whole.length === longest : words.every((word) => asked.some((one) => same(one, word)));
        found.set(use, Math.min(found.get(use) ?? PART, said ? USE : PART));
      }
    });
    return found;
  });
}

/** A file built before system 21.0.0, on this console or on any. */
export const mayCrash = (app, console) => (console ? app.consoles[console] === "risk" : Object.values(app.consoles).includes("risk"));

const FOLLOWED = 10;           // downloads a point of popularity counts as

/**
 * How much a homebrew is used, in powers of ten: its downloads, or what its popularity (tools/popularity.py) is worth of
 * them when that is more, for the files nobody downloads from its releases. Each of these takes one away,
 * as if ten times fewer people used it: nobody looks after it, its file may crash, it answers beside its main use.
 */
const worth = (app, console, beside) => Math.log10(1 + Math.max(app.downloads, FOLLOWED * app.points)) - Number(app.left) - Number(mayCrash(app, console)) - Number(beside);

/**
 * The homebrews that answer, the closest first, then the most used; then the best rated, then what changes the least. A risk its author documents counts for nothing.
 * `close`: none has every word, these have the most of them. `counts`: how many on each console, whichever is asked.
 */
export function search(ready, query, console = "") {
  const asked = terms(query), beside = new Set(), useful = new Set();
  const found = asked.map((term) => look(ready, term));
  used(ready, asked).forEach((uses, at) => {
    if (!uses.size) return;
    const { best } = found[at], needed = [...uses.values()].includes(USE);
    ready.apps.forEach((app, place) => {
      const cost = Math.min(...app.uses.map((use) => uses.get(use) ?? Infinity));
      // "Theme" is a need: a name that holds the word, as UpThemAll does, says nothing of it.
      if (needed && best.has(place)) best.set(place, Math.max(best.get(place), ABOUT));
      if (cost < (best.get(place) ?? Infinity)) best.set(place, cost);
      if (cost === USE) useful.add(place);
      if (cost === USE && uses.get(app.uses[0]) !== USE) beside.add(place);
    });
  });
  const said = asked.join("");
  const hits = new Map();
  for (const { best } of found) {
    for (const [at, cost] of best) {
      const hit = hits.get(at) ?? { app: ready.apps[at], has: 0, cost: 0, beside: beside.has(at), use: useful.has(at) };
      hit.has += 1;
      hit.cost = Math.max(hit.cost, cost);
      hits.set(at, hit);
    }
  }
  // A need or a category asked by its own name is all of it, after what answers it best.
  const called = ready.near.find((one) => one.called.includes(plain(query).trim()));
  if (called) {
    // There too, a name that holds the word says nothing of it.
    for (const hit of hits.values()) if (!hit.use) hit.cost = Math.max(hit.cost, ABOUT);
    ready.apps.forEach((app, at) => {
      if (app.category === called.key) hits.set(at, { app, has: asked.length, beside: beside.has(at), cost: Math.min(hits.get(at)?.cost ?? Infinity, 0.5) });
    });
  }
  const most = Math.max(0, ...[...hits.values()].map((hit) => hit.has));
  const all = [...hits.values()].filter((hit) => hit.has === most);
  for (const hit of all) if (parts(hit.app.name).join("") === said) hit.cost = -1;
  const counts = Object.fromEntries(ready.consoles.map((key) => [key, all.filter(({ app }) => key in app.consoles).length]));
  const apps = all.filter(({ app }) => !console || console in app.consoles)
    .sort((a, b) => a.cost - b.cost || worth(b.app, console, b.beside) - worth(a.app, console, a.beside) || (b.app.grade ?? 0) - (a.app.grade ?? 0) || a.app.reach - b.app.reach
      || (a.app.plain < b.app.plain ? -1 : 1))
    .map(({ app }) => app);
  return { apps, counts, total: all.length, close: Boolean(asked.length) && most < asked.length, words: new Set(found.flatMap((one) => [...one.words])) };
}

/** A text cut where the words found are: [[text, found?], ...]. */
export function marked(text, words) {
  const done = [];
  const put = (piece, found) => { if (piece) done.push([piece, found]); };
  let at = 0;
  for (const { 0: word, index } of text.matchAll(/[\p{L}\p{N}\p{M}]+/gu)) {
    put(text.slice(at, index), false);
    at = index + word.length;
    if (!CJK.test(word)) { put(word, [...named(word)].some((one) => words.has(one))); continue; }
    // No spaces: each letter knows whether it is in a word found.
    const letters = [...word], lit = letters.map(() => false), from = [];
    letters.forEach((letter, place) => { for (const _ of plain(letter)) from.push(place); });
    const whole = letters.map(plain).join("");
    for (const one of words) for (let start = whole.indexOf(one); start >= 0; start = whole.indexOf(one, start + 1)) lit.fill(true, from[start], from[start + one.length - 1] + 1);
    letters.forEach((letter, place) => { if (place && lit[place] === lit[place - 1]) done.at(-1)[0] += letter; else put(letter, lit[place]); });
  }
  put(text.slice(at), false);
  return done;
}

/** What else it does that says why it is here, when neither its name nor its summary does. */
export function reason(app, words) {
  const has = (text) => marked(text, words).some(([, found]) => found);
  return has(app.name) || has(app.author) || has(app.summary) ? "" : app.features.find(has) ?? "";
}

/** The two letters of each pair in a word: how near two words are when more than a slip parts them. */
const pairs = (word) => new Set(Array.from({ length: word.length - 1 }, (_, at) => word.slice(at, at + 2)));
const alike = (a, b) => { const one = pairs(a), other = pairs(b); return one.size + other.size ? 2 * [...one].filter((pair) => other.has(pair)).length / (one.size + other.size) : 0; };

/** The index's words nearest to one it does not have, as their authors write them: the closest first, then the most used. */
function nearest(ready, term) {
  if (CJK.test(term) || term.length < 3) return [];
  const most = Math.min(3, Math.max(1, Math.round(term.length / 3)));
  const found = [];
  for (const [word, places] of ready.vocabulary) {
    if (word.length < 3 || word === term) continue;
    const far = apart(term, word, most);
    if (far > most || (far > 1 && alike(term, word) < 0.4)) continue;
    let same = 0;
    while (same < term.length && word[same] === term[same]) same++;
    // One name used by millions, or a word that many share.
    const use = Math.log10(places.reduce((sum, place) => sum + 1 + ((place & 3) === NAME ? ready.apps[place >> 2].downloads : 0), 0));
    found.push({ word, places, cost: far * 2 + (same ? -same / 2 : 1.5) - use / 4 });
  }
  return found.sort((a, b) => a.cost - b.cost).filter((one, _, [best]) => one.cost <= best.cost + 1.5).slice(0, 6).map(({ word, places }) => {
    const whole = places.map((place) => ready.apps[place >> 2]).filter((app) => app.plain === word).sort((a, b) => b.downloads - a.downloads)[0];
    if (whole) return whole.name;
    for (const place of places) {
      const app = ready.apps[place >> 2];
      const written = `${app.summary} ${app.features.join(" ")} ${app.name}`.match(/[\p{L}\p{N}\p{M}]+/gu)?.find((one) => plain(one) === word);
      if (written) return written === written.toUpperCase() ? written : written.toLowerCase();
    }
    return word;
  });
}

/**
 * What to try when nothing has every word asked. `words`: the same query spelled as the index does, up to three, each with
 * an answer. `needs`: the categories nearest to it, by their own words, else by what those answers are for.
 */
export function rescue(ready, query, console = "") {
  const asked = terms(query);
  const right = asked.filter((term) => ready.vocabulary.has(term) || (term.length > 3 && [...ready.vocabulary.keys()].some((word) => word.startsWith(term))));
  const wrong = asked.filter((term) => !right.includes(term)), tried = new Map();
  if (wrong.length) {
    const near = wrong.map((term) => nearest(ready, term));
    for (let at = 0; at < 6 && tried.size < 3; at++) {
      // The next spelling of the first wrong word, with the best of the others. One that nothing is like is left out.
      const first = near.findIndex((one) => one.length);
      if (first < 0 || !near[first][at]) break;
      const said = [...asked].map((term) => (right.includes(term) ? term : near[wrong.indexOf(term)][wrong.indexOf(term) === first ? at : 0])).filter(Boolean).join(" ");
      const answer = search(ready, said, console);
      if (answer.apps.length && !answer.close && plain(said) !== plain(query) && ![...tried.keys()].some((one) => plain(one) === plain(said))) tried.set(said, answer);
    }
  }
  // The words are right but nothing has them all: each one alone.
  if (!tried.size && asked.length > 1) {
    for (const term of asked) {
      const said = right.includes(term) ? term : nearest(ready, term)[0], answer = said && !EMPTY.has(plain(said)) && search(ready, said, console);
      if (answer?.apps.length && !answer.close && tried.size < 3) tried.set(said, answer);
    }
  }
  const scores = new Map();
  for (const need of ready.near) {
    const held = [...new Set([...parts(need.about), ...parts(need.more)])].filter((word) => word.length > 2 && !EMPTY.has(word));
    const score = Math.max(0, ...asked.filter((term) => term.length > 2).flatMap((term) => held.map((word) => (word.startsWith(term) || (word.length > 3 && term.startsWith(word)) ? 1 : alike(term, word)))));
    if (score >= 0.6) scores.set(need.key, score);
  }
  const [best] = tried.values();
  if (!scores.size && best) for (const app of best.apps.slice(0, 5)) scores.set(app.category, (scores.get(app.category) ?? 0) + 1);
  return { words: [...tried.keys()], apps: best?.apps ?? [], lit: best?.words ?? new Set(), needs: [...scores].sort((a, b) => b[1] - a[1]).slice(0, 4).map(([key]) => key) };
}
