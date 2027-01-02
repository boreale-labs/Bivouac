"""The camps' gallery (site/camps.html, site/assets/camps.js) and the part of the camp's page that publishes
one (tools/camps.py). The camps are not in the page: the browser reads them from the branch `camps`.
"""
import json
from urllib.parse import quote

import camps
import devices
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, GITHUB

# Where the branch `camps` is read (.github/workflows/camps.yml writes it).
HOST = "https://raw.githubusercontent.com"
# The account's own camps, still open: closing one takes it down.
WITHDRAW = f"{GITHUB}/issues?q={quote(f'is:issue is:open label:{camps.LABEL} author:@me')}"
FORM = f"{GITHUB}/issues/new?template=camp.yml"


def words(catalog: dict) -> str:
    said = {key: catalog[f"camps_{key}"] for key in ("empty", "away", "see", "more", "count")}
    return attribute(json.dumps({**said, "consoles": CONSOLES}, ensure_ascii=False))


def page(catalog: dict) -> dict:
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["camps_title"]}</h1>\n    <p class="lede">{catalog["camps_lede"]}</p>\n  </section>',
        "symbols": art.symbols() + devices.symbols(), "words": words(catalog), "withdraw": WITHDRAW,
    }


def publish(catalog: dict, home: str) -> str:
    """On the camp's page: what would be seen, said before the way to GitHub (camps.js)."""
    return (f'<section class="section split" id="publish" hidden data-form="{attribute(FORM)}" data-few="{camps.FEWEST}" data-most="{camps.MOST}">\n'
            f'    <div class="section-head"><h2>{catalog["camps_publish"]}</h2><p>{catalog["camps_publish_text"]}</p></div>\n'
            f'    <div class="publish-what"><p>{catalog["camps_publish_seen"]}</p><p class="publish-apps"></p>\n'
            f'      <p class="publish-few" hidden>{catalog["camps_publish_few"].replace("{n}", str(camps.FEWEST))}</p>\n'
            f'      <p class="publish-most" hidden>{catalog["camps_publish_most"].replace("{n}", str(camps.MOST))}</p>\n'
            f'      <div class="actions"><a class="button primary publish-go" rel="noreferrer" target="_blank">{catalog["camps_publish_go"]}</a>'
            f'<a class="button" href="{home}camps/">{catalog["camps_publish_see"]}</a>'
            f'<a class="button" href="{attribute(WITHDRAW)}" rel="noreferrer" target="_blank">{catalog["camps_withdraw"]}</a></div>\n'
            f'    </div>\n  </section>')


def invite(catalog: dict, home: str) -> str:
    """The way to the gallery from the home page."""
    return f'<a class="read-card" href="{home}camps/"><strong>{catalog["camps_title"]}</strong><span>{catalog["camps_invite"]}</span></a>'
