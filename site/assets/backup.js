// The camp's optional backup to a Gist of the visitor (site/README.md, "Backup"; docs/interoperability.md): the token
// they pasted stays in this browser and goes to api.github.com only. Nothing of the page here, so that the tests run it.
export const KEY = "bivouac-sync";      // {schema, token, gist, url, at, etag, seen, error}
export const FILE = "bivouac-camp.json";
const CAMP = "bivouac-camp";
const SCHEMA = 1;
const API = "https://api.github.com";

const own = (one) => (one && typeof one === "object" ? one : {});
const parsed = (text) => { try { return JSON.parse(text); } catch { return null; } };

// How often a homebrew went in or out of a camp: odd, it is in; even, it was taken out. A camp written before these
// marks, or by a page that does not write them, is read from what it holds.
export const mark = (camp, key) => {
  const found = Number(camp.marks?.[key]) || 0;
  return Number(Object.hasOwn(own(camp.apps), key)) === found % 2 ? found : found + 1;
};

/** Two camps into one: the higher mark wins, so that a homebrew taken out stays out, in any order and without a clock.
 * The version seen comes from the side that looked last. With `fresh`, what `local` had taken out is not told. */
export const merge = (local, remote, fresh = false) => {
  const sides = [local, remote];
  const apps = {};
  const looked = {};
  const marks = {};
  for (const key of new Set(sides.flatMap((camp) => [...Object.keys(own(camp.apps)), ...Object.keys(own(camp.marks))]))) {
    const [mine, theirs] = sides.map((camp) => mark(camp, key));
    marks[key] = Math.max(fresh && mine % 2 === 0 ? 0 : mine, theirs);
    if (!marks[key]) delete marks[key];
    if (!(marks[key] % 2)) continue;
    const [last] = sides.filter((camp) => Object.hasOwn(own(camp.apps), key)).map((camp) => ({ version: camp.apps[key], at: camp.looked?.[key] ?? "" }))
      .sort((a, b) => b.at.localeCompare(a.at) || String(b.version).localeCompare(String(a.version)));
    apps[key] = last.version;
    if (last.at) looked[key] = last.at;
  }
  return { apps, looked, marks };
};

// The same camp says the same text, whatever the order of its keys.
export const told = (camp) => {
  const keys = [...new Set([...Object.keys(own(camp.apps)), ...Object.keys(own(camp.marks))])].sort();
  return JSON.stringify(keys.map((key) => [key, mark(camp, key), camp.apps?.[key] ?? null, camp.looked?.[key] ?? null]));
};

class Stop extends Error {
  constructor(why) { super(why); this.why = why; }
}

export const state = (storage = localStorage) => {
  const found = parsed(storage.getItem(KEY));
  return found && found.schema === SCHEMA ? found : null;
};
// One written by a newer site is left alone.
const newer = (storage) => Number(parsed(storage.getItem(KEY))?.schema) > SCHEMA;
const save = (storage, value) => storage.setItem(KEY, JSON.stringify({ ...value, schema: SCHEMA }));

const camp = (storage) => {
  const found = parsed(storage.getItem(CAMP));
  if (found && found.schema !== SCHEMA) throw new Stop("newer");
  return { ...found, schema: SCHEMA, apps: own(found?.apps), looked: own(found?.looked), marks: own(found?.marks) };
};

const ask = async (env, token, path, { method = "GET", body, etag } = {}) => {
  let answer;
  try {
    answer = await env.fetch(`${API}${path}`, {
      method, cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer",
      headers: { Accept: "application/vnd.github+json", Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}), ...(etag ? { "If-None-Match": etag } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
  } catch { throw new Stop("later"); }
  if (answer.status === 401 || (answer.status === 403 && answer.headers.get("x-ratelimit-remaining") !== "0" && !answer.headers.get("retry-after"))) throw new Stop("token");
  if (answer.status === 404) throw new Stop("gone");
  if (!answer.ok && answer.status !== 304) throw new Stop("later");
  return answer;
};

// The camp a Gist holds. One of a newer site, or one that cannot be read, is never written over.
const inside = (text) => {
  const found = parsed(text);
  if (Number(found?.schema) > SCHEMA) throw new Stop("newer");
  if (found?.schema !== SCHEMA) throw new Stop("broken");
  return found;
};
const contentOf = (gist) => {
  const file = gist.files?.[FILE];
  if (!file) throw new Stop("gone");
  if (file.truncated) throw new Stop("broken");
  return file.content;
};
const files = (value) => ({ [FILE]: { content: `${JSON.stringify(value, null, 1)}\n` } });

// Reads the Gist, joins it with this browser's camp, writes each side that lacks something.
const exchange = async (env, known, fresh = false) => {
  const answer = await ask(env, known.token, `/gists/${known.gist}`, { etag: known.seen ? known.etag : "" });
  let text = known.seen;
  let gist = null;
  if (answer.status !== 304) {
    gist = await answer.json();
    text = contentOf(gist);
  }
  const remote = inside(text);
  // Read once the answer is here: what changed meanwhile is in.
  const local = camp(env.storage);
  const both = merge(local, remote, fresh);
  const changed = told(both) !== told(local);
  if (changed) env.storage.setItem(CAMP, JSON.stringify({ ...local, ...both }));
  const next = { ...known, url: gist?.html_url ?? known.url, etag: answer.status === 304 ? known.etag : answer.headers.get("etag") ?? "", seen: text, error: "", at: env.now() };
  if (told(both) !== told(remote)) {
    const written = { ...remote, ...both };
    await ask(env, known.token, `/gists/${known.gist}`, { method: "PATCH", body: { files: files(written) } });
    Object.assign(next, { etag: "", seen: JSON.stringify(written) });
  }
  return { next, changed };
};

// One exchange at a time, over every tab.
const alone = (run) => (globalThis.navigator?.locks ? navigator.locks.request(KEY, run) : run());
const here = () => ({ storage: localStorage, fetch: (...asked) => fetch(...asked), now: () => new Date().toISOString() });

const failed = (error) => {
  if (!(error instanceof Stop)) throw error;
  return { error: error.why };
};

/** Brings this browser and the Gist together: {changed} says that the camp here is not what it was. */
export const sync = (env = here()) => alone(async () => {
  const known = state(env.storage);
  if (!known?.token) return { off: true };
  try {
    const { next, changed } = await exchange(env, known);
    if (state(env.storage)?.token !== known.token) return { off: true, changed };
    save(env.storage, next);
    return { changed };
  } catch (error) {
    const { error: why } = failed(error);
    if (state(env.storage)?.token !== known.token) return { off: true };
    // A token GitHub refuses, or a Gist deleted elsewhere: nothing more is asked until the visitor says.
    // Said on the page until then, whichever page met it.
    if (why === "gone") save(env.storage, { error: why });
    else save(env.storage, { ...known, error: why, ...(why === "token" ? { token: "" } : {}) });
    return { error: why };
  }
});

// The oldest of the account's Gists that holds a camp: two devices turned on at once end up on the same one.
const find = async (env, token) => {
  const found = [];
  for (let page = 1; page <= 30; page += 1) {
    const list = await (await ask(env, token, `/gists?per_page=100&page=${page}`)).json();
    found.push(...list.filter((gist) => gist.files?.[FILE]));
    if (list.length < 100) break;
  }
  return found.sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)))[0] ?? null;
};

/** Turns the backup on with a token: the account's camp is joined with this one, or its Gist is made. */
export const connect = (token, env = here()) => alone(async () => {
  if (newer(env.storage)) return { error: "newer" };
  if (!/^\w{20,255}$/.test(token)) return { error: "token" };
  try {
    const before = state(env.storage);
    let gist = await find(env, token);
    let made = null;
    if (!gist) {
      const local = camp(env.storage);
      made = { schema: SCHEMA, ...merge(local, {}) };
      gist = await (await ask(env, token, "/gists", { method: "POST", body: { description: "Bivouac camp", public: false, files: files(made) } })).json();
    }
    const known = { token, gist: gist.id, url: gist.html_url, etag: "", seen: made ? JSON.stringify(made) : "", error: "" };
    // A Gist this browser never knew: the two camps are joined, with nothing taken out of the other.
    const { next, changed } = await exchange(env, known, before?.gist !== gist.id);
    save(env.storage, next);
    return { changed };
  } catch (error) {
    return failed(error);
  }
});

/** This browser forgets the token. The camp stays here, the Gist at GitHub. */
export const disconnect = (env = here()) => alone(async () => {
  if (!newer(env.storage)) env.storage.removeItem(KEY);
  return {};
});

/** Deletes the Gist, with its history, then forgets the token. */
export const erase = (env = here()) => alone(async () => {
  const known = state(env.storage);
  if (!known?.token) return { off: true };
  try {
    await ask(env, known.token, `/gists/${known.gist}`, { method: "DELETE" });
  } catch (error) {
    const { error: why } = failed(error);
    if (why !== "gone") return { error: why };
  }
  env.storage.removeItem(KEY);
  return {};
});
