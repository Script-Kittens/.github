"""Check that every picture and link in a README still works.

Fails on a missing picture, a page that is gone, or a dead Discord invite.
Sites that are busy or block robots only give a warning.
"""
import re
import sys
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

GONE = {404, 410}


def find_links(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    found = re.findall(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", text, flags=re.I)
    found += re.findall(r"\]\(\s*<?([^)\s>]+)", text)
    return list(dict.fromkeys(unescape(link) for link in found))


def check_web(url):
    """Return "ok", "gone: why" or "unsure: why"."""
    parts = urlsplit(url)
    invite = None
    if parts.hostname == "discord.gg":
        invite = parts.path.strip("/")
    elif parts.hostname in ("discord.com", "www.discord.com") and parts.path.startswith("/invite/"):
        invite = parts.path.split("/")[2]
    if invite:
        # The invite page loads even for a dead invite, so ask Discord's API.
        url = f"https://discord.com/api/v10/invites/{invite}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (README link check)"})
    try:
        with urllib.request.urlopen(request, timeout=20):
            return "ok"
    except urllib.error.HTTPError as error:
        kind = "gone" if error.code in GONE else "unsure"
        return f"{kind}: HTTP {error.code}"
    except OSError as error:
        return f"unsure: {error}"


def main(readme):
    readme = Path(readme)
    bad = 0
    for link in find_links(readme.read_text(encoding="utf-8")):
        if link.startswith(("#", "mailto:")):
            continue
        if link.startswith(("http://", "https://")):
            result = check_web(link)
        else:
            path = unquote(link.split("#")[0].split("?")[0])
            result = "ok" if (readme.parent / path).is_file() else "gone: file not found"
        print(f"{result:30} {link}")
        if result.startswith("gone"):
            print(f"::error file={readme}::{link} is broken ({result})")
            bad += 1
        elif result.startswith("unsure"):
            print(f"::warning file={readme}::could not check {link} ({result})")
    print(f"{bad} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
