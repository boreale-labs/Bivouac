"""The camp's backup to a Gist (site/assets/backup.js), run by Node.js against a GitHub made up around it."""
import unittest

from tests.test_camp import ASSETS, NODE, Running

# Devices are browsers with their own storage; GitHub is a map of Gists. Each step is one thing a visitor does.
STEPS = """
const { connect, sync, disconnect, erase, merge, told } = await import(asked.module);
const gists = new Map();
let made = 0;
const sent = [];
const github = (down) => async (address, { method, headers, body }) => {
  const url = new URL(address);
  if (url.origin !== "https://api.github.com") throw new Error(address);
  sent.push(`${method} ${url.pathname}`);
  const answer = (status, value, more = {}) => new Response(value === undefined ? null : JSON.stringify(value), { status, headers: more });
  if (down.why === "offline") throw new TypeError("no internet");
  if (headers.Authorization !== "Bearer " + "t".repeat(30)) return answer(401, {});
  const id = url.pathname.split("/")[2];
  if (method === "GET" && !id) return answer(200, [...gists.values()]);
  if (method === "POST") {
    const gist = { ...JSON.parse(body), id: `g${++made}`, html_url: `https://gist.github.com/g${made}`, created_at: `${made}`, rev: 1 };
    gists.set(gist.id, gist);
    return answer(201, gist);
  }
  const gist = gists.get(id);
  if (!gist) return answer(404, {});
  if (method === "DELETE") { gists.delete(id); return answer(204); }
  if (method === "PATCH") { Object.assign(gist.files, JSON.parse(body).files); gist.rev += 1; return answer(200, gist); }
  const etag = `"${gist.rev}"`;
  return headers["If-None-Match"] === etag ? answer(304) : answer(200, gist, { etag });
};
const devices = new Map();
const device = (name) => {
  if (!devices.has(name)) {
    const held = new Map();
    const down = {};
    let at = 0;
    devices.set(name, { held, down, env: { storage: { getItem: (key) => held.get(key) ?? null, setItem: (key, value) => held.set(key, value), removeItem: (key) => held.delete(key) }, fetch: github(down), now: () => `${++at}` } });
  }
  return devices.get(name);
};
const camp = (name) => JSON.parse(device(name).held.get("bivouac-camp") ?? "null");
const results = [];
for (const [name, what, given] of asked.steps) {
  const one = device(name);
  if (what === "camp") one.held.set("bivouac-camp", JSON.stringify(given));
  else if (what === "down") one.down.why = given;
  else if (what === "gist") for (const gist of gists.values()) gist.files["bivouac-camp.json"] = { content: given }, gist.rev += 1;
  else if (what === "read") results.push({ camp: camp(name), state: JSON.parse(one.held.get("bivouac-sync") ?? "null"), gists: [...gists.values()].map((gist) => gist.files["bivouac-camp.json"].content), sent: sent.splice(0) });
  else results.push(await ({ connect: () => connect(given ?? "t".repeat(30), one.env), sync: () => sync(one.env), disconnect: () => disconnect(one.env), erase: () => erase(one.env) })[what]());
}
tell(results);
"""
MERGE = """
const { merge, told } = await import(asked.module);
tell(asked.pairs.map(([a, b]) => ({ one: told(merge(a, b)), other: told(merge(b, a)), apps: merge(a, b).apps })));
"""


def camp(*ids, **more):
    return {"schema": 1, "apps": {f"{one}@switch": "1.0" for one in ids}, "looked": {}, **more}


def ids(found):
    return sorted(key.split("@")[0] for key in found["apps"])


@unittest.skipUnless(NODE, "Node.js runs the site's scripts")
class Backup(Running):
    def steps(self, *steps):
        return self.run_node(STEPS, module=(ASSETS / "backup.js").as_uri(), steps=[list(step) + [None] * (3 - len(step)) for step in steps])

    def test_two_camps_are_one_in_any_order_and_a_removal_stays(self):
        kept = camp("jksv", "edizon")
        removed = camp("jksv", marks={"jksv@switch": 1, "edizon@switch": 2})
        again = camp("edizon", marks={"edizon@switch": 3})
        pairs = [[kept, removed], [removed, again], [camp("a"), camp("b")]]
        found = self.run_node(MERGE, module=(ASSETS / "backup.js").as_uri(), pairs=pairs)
        for one in found:
            self.assertEqual(one["one"], one["other"])
        self.assertEqual([ids(one) for one in found], [["jksv"], ["edizon", "jksv"], ["a", "b"]])

    def test_a_camp_follows_to_another_device_and_removals_too(self):
        removed = camp("jksv", marks={"jksv@switch": 1, "edizon@switch": 2})
        results = self.steps(("phone", "camp", camp("jksv", "edizon")), ("phone", "connect"),
                             ("desk", "camp", camp("sphaira")), ("desk", "connect"),
                             ("phone", "sync"), ("phone", "read"),
                             ("phone", "camp", {**removed, "apps": {"jksv@switch": "1.0", "sphaira@switch": "1.0"}, "marks": {"jksv@switch": 1, "sphaira@switch": 1, "edizon@switch": 2}}),
                             ("phone", "sync"), ("desk", "sync"), ("desk", "read"))
        phone, desk = results[3], results[-1]
        self.assertEqual(ids(phone["camp"]), ["edizon", "jksv", "sphaira"])
        self.assertEqual(ids(desk["camp"]), ["jksv", "sphaira"])
        self.assertEqual(len(desk["gists"]), 1)

    def test_a_first_link_takes_nothing_out_of_the_other_camp(self):
        results = self.steps(("phone", "camp", camp("jksv")), ("phone", "connect"),
                             ("desk", "camp", camp(marks={"jksv@switch": 2})), ("desk", "connect"), ("desk", "read"))
        self.assertEqual(ids(results[-1]["camp"]), ["jksv"])

    def test_nothing_is_written_when_nothing_changed(self):
        results = self.steps(("phone", "camp", camp("jksv")), ("phone", "connect"), ("phone", "sync"), ("phone", "read"), ("phone", "sync"), ("phone", "read"))
        self.assertEqual(results[-1]["sent"], ["GET /gists/g1"])

    def test_a_newer_or_unreadable_file_is_never_written_over(self):
        for content, why in (('{"schema": 2, "new": true}', "newer"), ("not a camp", "broken")):
            results = self.steps(("phone", "camp", camp("jksv")), ("phone", "connect"), ("phone", "gist", content), ("phone", "sync"), ("phone", "read"),
                                 ("desk", "connect"), ("desk", "read"))
            self.assertEqual(results[1], {"error": why})
            self.assertEqual(results[-1]["gists"], [content])
            self.assertEqual(results[-2], {"error": why})

    def test_what_stops_it(self):
        results = self.steps(("phone", "connect", "w" * 30), ("phone", "read"), ("phone", "connect"),
                             ("desk", "connect"), ("phone", "down", "offline"), ("phone", "sync"), ("phone", "read"),
                             ("phone", "down"), ("desk", "erase"), ("desk", "read"), ("phone", "sync"), ("phone", "read"))
        self.assertEqual(results[0], {"error": "token"})
        self.assertIsNone(results[1]["state"])
        self.assertEqual(results[4], {"error": "later"})
        self.assertTrue(results[5]["state"]["token"])
        self.assertEqual(results[7]["gists"], [])
        # Deleted from the other device: this one stops, keeps its camp and makes no new Gist.
        self.assertEqual(results[8], {"error": "gone"})
        self.assertEqual(results[9]["state"], {"schema": 1, "error": "gone"})
        self.assertNotIn("POST /gists", results[9]["sent"])

    def test_disconnecting_leaves_the_gist_and_the_camp(self):
        results = self.steps(("phone", "camp", camp("jksv")), ("phone", "connect"), ("phone", "disconnect"), ("phone", "read"))
        self.assertIsNone(results[-1]["state"])
        self.assertEqual(ids(results[-1]["camp"]), ["jksv"])
        self.assertEqual(len(results[-1]["gists"]), 1)


if __name__ == "__main__":
    unittest.main()
