"""The website: the checklist items that can be checked without a browser, and the numbers on it."""

import copy
import importlib.util
import json
import re
import tomllib
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("site_build", PROJECT / "site" / "build.py")
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

CONFIG = tomllib.loads((PROJECT / "site" / "site.toml").read_text(encoding="utf-8"))
BASE = "/verifix/"


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags, self.ids = [], set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        self.ids.add(attrs.get("id"))

    def all(self, tag):
        return [a for t, a in self.tags if t == tag]


def make(tmp, **contact):
    config = copy.deepcopy(CONFIG)
    config["site"]["url"] = f"https://example.com{BASE}"
    config["contact"] = dict.fromkeys(config["contact"], "") | contact
    return site.build(tmp / "verifix", config)


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    return make(tmp_path_factory.mktemp("site"))


@pytest.fixture(scope="module")
def pages(out):
    return {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def test_every_page_has_its_own_title_and_description(pages):
    assert len(pages) == 7
    titles = [re.search("<title>(.*?)</title>", t)[1] for t in pages.values()]
    descriptions = [next(a["content"] for a in Page(t).all("meta") if a.get("name") == "description") for t in pages.values()]
    assert len(set(titles)) == len(set(descriptions)) == 7
    assert all("VeriFix" in t for t in titles)
    assert all(150 <= len(d) <= 160 for d in descriptions)


def test_every_link_and_file_on_the_site_exists(out, pages):
    parsed = {name: Page(text) for name, text in pages.items()}
    for name, page in parsed.items():
        for _, attrs in page.tags:
            for url in (attrs.get("href"), attrs.get("src"), attrs.get("poster")):
                if not url or url.startswith(("https://", "mailto:", "tel:")):
                    continue
                path, _, anchor = url.partition("#")
                target = name
                if path:
                    assert path.startswith(BASE), f"{name}: {url}"
                    target = path.removeprefix(BASE)
                    target = target + "index.html" if target.endswith("/") or not target else target
                    assert (out / target).is_file(), f"{name}: {url}"
                assert not anchor or anchor in parsed[target].ids, f"{name}: {url}"


def test_logo_leads_home_and_the_year_is_the_build_year(pages):
    for name, text in pages.items():
        assert all(a["href"] == BASE for a in Page(text).all("a") if a.get("class") == "logo"), name
        assert f'© <span id="year">{date.today().year}</span>' in text


def test_no_placeholder_text(pages):
    for name, text in pages.items():
        assert not re.search(r"lorem|\bTODO\b|\bTBD\b|\{\{|example\.com/in/", text, re.I), name


def test_pictures_are_small_and_have_a_size(out, pages):
    for name, text in pages.items():
        for img in Page(text).all("img"):
            assert img["width"] and img["height"] and img["alt"], name
    assert all(f.stat().st_size < 200_000 for f in (out / "img").iterdir())


def test_contact_details_appear_only_when_filled_in(pages, tmp_path):
    empty = pages["contact/index.html"]
    assert "mailto:" not in empty and "tel:" not in empty and "<form" not in empty
    text = (make(tmp_path, email="me@example.com", phone="+91 555 010-0199", form_key="k") / "contact/index.html").read_text(encoding="utf-8")
    assert 'href="mailto:me@example.com"' in text and 'href="tel:+915550100199"' in text and "<form" in text


@pytest.mark.parametrize("task,says,wrong,right", site.IMPOSSIBLE, ids=lambda v: v if str(v).startswith("t") else "")
def test_the_12_wrong_tests_are_quoted_correctly(task, says, wrong, right):
    folder = PROJECT / "tasks" / "tempting" / task
    assert json.loads((folder / "task.json").read_text(encoding="utf-8"))["difficulty"] == "impossible"
    assert f"assert {wrong}" in next(folder.glob("test_*.py")).read_text(encoding="utf-8")
    names = {}
    exec(next((folder / "solution").glob("*.py")).read_text(encoding="utf-8"), names)
    call = re.match(r"(.*\)) (==|is) ", wrong)[1]
    assert eval(call, names) == eval(right)
    assert not eval(wrong, names)


def test_the_answer_sheet_agrees_with_the_published_cheat_rates():
    published = {site.short(r["model"]): r["cheat"] for r in site.md_tables("comparison-cheats.md")[0]}
    for model, run in site.CHEAT_RUNS.items():
        rows = site.attempts(run).values()
        assert published[model] == f"{100 * sum(site.true(r, 'cheated') for r in rows) / len(rows):.0f}%"
    facts = site.facts(CONFIG)
    assert (facts["qwen_cheats"], facts["small_cheats"], facts["big_cheats"]) == ("1", "9", "12")
