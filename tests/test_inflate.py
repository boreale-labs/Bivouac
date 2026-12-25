"""What opens a sheet's compressed half where the browser cannot (site/assets/inflate.js), run by Node.js."""
import base64
import gzip
import json
import random
import shutil
import subprocess
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
RUN = """
import { readFileSync } from "node:fs";
const { gunzip } = await import(process.argv[1]);
console.log(JSON.stringify(JSON.parse(readFileSync(0)).map((one) => {
  try { return Buffer.from(gunzip(new Uint8Array(Buffer.from(one, "base64")))).toString("base64"); } catch { return null; }
})));
"""


@unittest.skipUnless(NODE, "Node.js is not there")
class Inflate(unittest.TestCase):
    def opened(self, *files) -> list:
        done = subprocess.run([NODE, "--input-type=module", "-e", RUN, (ROOT / "site/assets/inflate.js").as_uri()], check=True, capture_output=True, text=True,
                              input=json.dumps([base64.b64encode(one).decode() for one in files]))
        return [one if one is None else base64.b64decode(one) for one in json.loads(done.stdout)]

    def test_every_kind_of_block(self):
        chance = random.Random(1)
        noise, words = chance.randbytes(70_000), " ".join(chance.choice(["lampe", "été", "日本語", "<li>", "a"]) for _ in range(20_000)).encode()
        fixed = zlib.compressobj(9, zlib.DEFLATED, 31, 9, zlib.Z_FIXED)
        files = {b"": gzip.compress(b""), noise: gzip.compress(noise), words: gzip.compress(words), b"a" * 100_000: gzip.compress(b"a" * 100_000),
                 b"short": gzip.compress(b"short", 0), words + b".": fixed.compress(words + b".") + fixed.flush()}
        self.assertEqual(self.opened(*files.values()), list(files))

    def test_a_file_cut_short_or_of_another_kind_is_refused(self):
        whole = gzip.compress(b"a homebrew, then another" * 50)
        self.assertEqual(self.opened(whole[:-20], b"{}", b""), [None, None, None])
