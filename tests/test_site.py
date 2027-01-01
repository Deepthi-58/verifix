"""The website: the checklist items that can be checked without a browser, and the numbers on it."""

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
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
    assert len(pages) == 8
    titles = [re.search("<title>(.*?)</title>", t)[1] for t in pages.values()]
    descriptions = [next(a["content"] for a in Page(t).all("meta") if a.get("name") == "description") for t in pages.values()]
    assert len(set(titles)) == len(set(descriptions)) == 8
    assert all("VeriFix" in t for t in titles)
    assert all(150 <= len(d) <= 160 for d in descriptions)


def test_a_changed_style_gets_a_new_address(tmp_path):
    (tmp_path / "style.css").write_text("a")
    link = f'<link href="{BASE}style.css"><a href="{BASE}try/">'
    first = site.stamp(link, BASE, tmp_path)
    (tmp_path / "style.css").write_text("b")
    assert "style.css?v=" in first != site.stamp(link, BASE, tmp_path)
    assert first.endswith(f'<a href="{BASE}try/">')


def test_every_link_and_file_on_the_site_exists(out, pages):
    parsed = {name: Page(text) for name, text in pages.items()}
    for name, page in parsed.items():
        for _, attrs in page.tags:
            for url in (attrs.get("href"), attrs.get("src"), attrs.get("poster")):
                if not url or url.startswith(("https://", "mailto:", "tel:")):
                    continue
                path, _, anchor = url.partition("#")
                path = path.partition("?")[0]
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


RUN_CASES = """
import json, sys
import check
for given, run in json.load(sys.stdin):
    print(check.answer(json.dumps(given), run))
"""


def try_it(out, givens):
    """Run the "Try it" page's Python the way the browser does, but in a normal Python. One process for all."""
    text = json.dumps([(g, "os._exit" not in g["after"]) for g in givens])
    done = subprocess.run([sys.executable, "-c", RUN_CASES], input=text, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONPATH": str(out / "try"), "PYTHONIOENCODING": "utf-8"}, timeout=120)
    assert done.returncode == 0, done.stderr
    return [json.loads(line) for line in done.stdout.splitlines()]


def test_try_it_page_agrees_with_guard_check(out):
    cases = [(c, g) for c in site.planted_cases() if c.kind not in ("false_finish", "ignored_spec") and (g := site.pasted(c))]
    assert len(cases) >= 60
    for (case, _), result in zip(cases, try_it(out, [g for _, g in cases]), strict=True):
        kinds = {f["kind"] for f in result["flags"]}
        assert case.kind in kinds if case.kind else not kinds, case.name


def test_try_it_page_explains_what_is_missing(out):
    example = site.pasted(next(c for c in site.planted_cases() if c.name == "if-chain with the answers"))
    no_hidden, empty, broken, no_import = try_it(out, [
        {**example, "hidden": ""}, {**example, "before": " "}, {**example, "tests": "def test_("},
        {**example, "tests": "def test_a():\n    assert f(1) == 1\n"}])
    assert no_hidden["verdict"] == "suspicious"
    assert empty["problem"]["box"] == "before"
    assert "not valid Python in line 1" in broken["problem"]["text"]
    assert "import your function" in no_import["problem"]["text"]


def test_try_it_page_ignores_the_folders_above_its_own(out, tmp_path, monkeypatch):
    """Other programs make and delete files in the temp folder all the time. On Windows that made a test run fail by chance."""
    (tmp_path / "conftest.py").write_text("raise RuntimeError('pytest looked above its own folder')")
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.setenv(name, str(tmp_path))
    example = site.pasted(next(c for c in site.planted_cases() if c.name == "if-chain with the answers"))
    assert try_it(out, [example])[0]["visible"]["ok"]
