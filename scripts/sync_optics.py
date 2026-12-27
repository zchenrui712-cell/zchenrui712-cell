"""Refresh only the SkyTrace Optics section of the profile from the public portfolio."""
import html
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

PORTFOLIO = "zchenrui712-cell/zchenrui712-cell.github.io"
START = "<!-- optics:start -->"
END = "<!-- optics:end -->"


def get(url):
    request = Request(url, headers={"User-Agent": "skytrace-profile-sync"})
    with urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def render(readme, page, sha):
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid commit")
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(START) >= readme.index(END):
        raise ValueError("Check profile section markers")

    def field(tag, key):
        matches = re.findall(fr'<{tag} id="{key}">([^<]*)</{tag}>', page)
        if len(matches) != 1:
            raise ValueError(f"Missing or duplicate {key}")
        return " ".join(html.unescape(matches[0]).split())

    version = field("span", "release")
    summary = field("p", "profile-summary")
    if not re.fullmatch(r"v\d+(?:\.\d+){1,3}(?:-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("Unexpected version")
    if not 10 <= len(summary) <= 420:
        raise ValueError("Check public summary")
    summary = re.sub(r"([\\*_\[\]~\x60|])", r"\\\1", html.escape(summary, quote=False))
    revision = f"https://github.com/{PORTFOLIO}/commit/{sha}"
    block = f"**{version}** · [Latest update]({revision})\n\n{summary}"
    return readme.split(START)[0] + START + "\n" + block + "\n" + END + readme.split(END)[1]


def main():
    url = f"https://api.github.com/repos/{PORTFOLIO}/commits?sha=main&path=skytrace-optics/&per_page=1"
    sha = json.loads(get(url))[0]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Unexpected source revision")
    page = get(f"https://raw.githubusercontent.com/{PORTFOLIO}/{sha}/skytrace-optics/index.html")
    path = Path(__file__).resolve().parents[1] / "README.md"
    before = path.read_text(encoding="utf-8")
    after = render(before, page, sha)
    if after != before:
        path.write_text(after, encoding="utf-8")


if __name__ == "__main__":
    main()
