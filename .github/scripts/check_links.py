#!/usr/bin/env python3
"""Fail on a link of the built site that leads nowhere on the site, or that has no name.

    python3 .github/scripts/check_links.py dist
    python3 .github/scripts/check_links.py --self-test

It reads the pages a visitor gets, so it covers written and generated pages, the menu and the
components alike. A target is a page, an anchor on a page, or a file. Links to other sites are not read.
"""

from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urldefrag


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []  # [address, whether a screen reader has something to say]
        self.open = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.open = [attrs["href"], bool(attrs.get("aria-label") or attrs.get("title"))]
            self.links.append(self.open)
        elif self.open and attrs.get("alt"):
            self.open[1] = True

    def handle_data(self, data):
        if self.open and data.strip():
            self.open[1] = True

    def handle_endtag(self, tag):
        if tag == "a":
            self.open = None


def check(root):
    """Return (pages, links, problems) of the site built in root."""
    pages = {}
    for file in sorted(root.rglob("*.html")):
        page = Page()
        page.feed(file.read_text(encoding="utf-8"))
        pages["/" + file.relative_to(root).as_posix().removesuffix("index.html")] = page
    links, problems = 0, [] if pages else [f"{root} holds no page"]
    for here, page in pages.items():
        for address, named in page.links:
            links += 1
            if not named:
                problems.append(f"{here}: the link to {address} has no name")
            if address.startswith(("http:", "https:", "mailto:", "//")):
                continue
            if address.startswith("#"):
                path, anchor = here, address[1:]
            elif address.startswith("/"):
                path, anchor = urldefrag(address)
                path = unquote(path.split("?")[0])
            else:
                problems.append(f"{here}: {address} is not an address from the root of the site")
                continue
            target = pages.get(path) or pages.get(path + "/")
            if target is None:
                if not (root / path.lstrip("/")).is_file():
                    problems.append(f"{here}: {address} leads to no page")
            elif anchor and not {anchor, unquote(anchor)} & target.ids:
                problems.append(f"{here}: {address} leads to no place on that page")
    return len(pages), links, problems


def self_test():
    good = '<h2 id="a b">x</h2><a href="/two/#top">two</a><a href="#a%20b">here</a><a href="/f.svg">file</a>' \
           '<a href="/two">no slash</a><a href="/two/?a=b#top">query</a><a href="/b%20c/">space</a>' \
           '<a href="https://example.com/x">away</a><a href="http://example.com/">away</a>' \
           '<a href="//example.com/x">away</a><a href="mailto:a@example.com">mail</a>' \
           '<link href="style.css"><a>no address</a><img alt="no link"><a href="/two/"><b></b>two</a>' \
           '<a href="/two/"><i title="x"></i><img alt="two"></a><a href="/two/" aria-label="two"></a><a href="/two/" title="two"></a>'
    cases = {
        "a site with good links": (good, None),
        "a page that is not there": ('<a href="/three/">x</a>', "leads to no page"),
        "an anchor that is not there": ('<a href="/two/#gone">x</a>', "leads to no place"),
        "an anchor that is not on this page": ('<a href="#gone">x</a>', "leads to no place"),
        "a relative address": ('<a href="two/">x</a>', "not an address from the root"),
        "a link with only a drawing in it": ('<a href="/two/"><svg></svg></a>', "has no name"),
        "a link with only an unnamed picture in it": ('<a href="/two/"><img alt=""></a>', "has no name"),
        "a link with only a space in it": ('<a href="/two/"> </a>', "has no name"),
        "an empty link before a text": ('<a href="/two/"></a> two', "has no name"),
        "a site without a page": (None, "holds no page"),
    }
    failed = 0
    for what, (html, expected) in cases.items():
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            site = {"index.html": html, "two/index.html": '<h2 id="top">x</h2>', "b c/index.html": "x", "f.svg": "<svg/>"}
            for name, text in site.items() if html else ():
                (root / name).parent.mkdir(exist_ok=True)
                (root / name).write_text(text)
            run = subprocess.run([sys.executable, __file__, temp], capture_output=True, text=True)
        *problems, count = run.stdout.splitlines()
        wanted = [] if expected is None else [expected]
        ok = run.returncode == len(wanted) and count.endswith(f" {len(wanted)} problems") \
            and len(problems) == len(wanted) and all(want in problem for want, problem in zip(wanted, problems))
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {what}: {'; '.join(problems) or 'accepted'}")
    return failed


def main():
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(1 if self_test() else 0)
    pages, links, problems = check(Path(sys.argv[1]))
    for problem in problems:
        print(problem)
    print(f"{pages} pages, {links} links, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
