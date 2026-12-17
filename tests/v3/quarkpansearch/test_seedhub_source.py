# -*- coding: utf-8 -*-
from __future__ import annotations

import time
import unittest
from urllib.parse import quote, urljoin

import pluginpkg  # noqa: F401
from quarkpansearch.search.seedhub.client import SeedHubClient  # noqa: E402
from quarkpansearch.search.seedhub.provider import SeedHubSource  # noqa: E402
from quarkpansearch.search.types import SearchCandidate, SearchSourceError  # noqa: E402


SEARCH_HTML = """
<html><body>
  <a href="/movies/101/">斗破苍穹</a>
  <a href="https://seedhub.cc/movies/202/">凡人修仙传</a>
  <a href="/movies/101/">斗破苍穹 重复</a>
  <a href="/movies/303/">三体</a>
  <a href="/other/1/">无关链接</a>
</body></html>
"""

DETAIL_HTML = """
<html><body>
  <a href="/link_start/?redirect_to=https%3A%2F%2Fpan.quark.cn%2Fs%2Fabc123">夸克转跳</a>
  <a href="https://pan.quark.cn/s/direct999?pwd=xyz">直链夸克</a>
  <a href="https://pan.baidu.com/s/bbb">百度网盘</a>
  <a href="/link_start/?redirect_to=https://www.aliyundrive.com/s/yyy">阿里转跳</a>
</body></html>
"""


class FakeResponse:
    def __init__(self, text: str = "", url: str = "", status_code: int = 200) -> None:
        self.text = text
        self.url = url
        self.status_code = status_code


class FakeSession:
    def __init__(self, pages: dict[str, FakeResponse]) -> None:
        self.pages = pages
        self.gets: list[tuple[str, dict]] = []

    def get(self, url: str, **kwargs):
        self.gets.append((url, kwargs))
        if url not in self.pages:
            raise AssertionError(f"unexpected GET {url}")
        return self.pages[url]


def _search_url(keyword: str, base: str = "https://seedhub.cc") -> str:
    return f"{base}/s/{quote(keyword)}/"


class SeedHubClientTests(unittest.TestCase):
    def test_default_base_url_is_seedhub_cc(self):
        client = SeedHubClient(session=FakeSession({}))
        self.assertEqual(client.base_url, "https://seedhub.cc")

    def test_search_movies_parses_id_and_title_and_dedupes(self):
        url = _search_url("斗破")
        session = FakeSession({url: FakeResponse(SEARCH_HTML, url)})
        client = SeedHubClient(session=session)
        movies = client.search_movies("斗破", limit=10)
        self.assertEqual(
            movies,
            [
                {"id": "101", "title": "斗破苍穹"},
                {"id": "202", "title": "凡人修仙传"},
                {"id": "303", "title": "三体"},
            ],
        )
        self.assertEqual(session.gets[0][0], url)
        self.assertEqual(session.gets[0][1].get("timeout"), 20)

    def test_search_movies_respects_limit(self):
        url = _search_url("斗破")
        session = FakeSession({url: FakeResponse(SEARCH_HTML, url)})
        movies = SeedHubClient(session=session).search_movies("斗破", limit=2)
        self.assertEqual([m["id"] for m in movies], ["101", "202"])

    def test_search_movies_empty_keyword_skips_http(self):
        session = FakeSession({})
        self.assertEqual(SeedHubClient(session=session).search_movies("  ", limit=5), [])
        self.assertEqual(session.gets, [])

    def test_fetch_quark_links_keeps_quark_only_and_follows_link_start(self):
        base = "https://seedhub.cc"
        detail = f"{base}/movies/101/"
        link_start = urljoin(base, "/link_start/?redirect_to=https%3A%2F%2Fpan.quark.cn%2Fs%2Fabc123")
        ali_start = urljoin(base, "/link_start/?redirect_to=https://www.aliyundrive.com/s/yyy")
        session = FakeSession(
            {
                detail: FakeResponse(DETAIL_HTML, detail),
                link_start: FakeResponse("", "https://pan.quark.cn/s/abc123"),
                ali_start: FakeResponse("", "https://www.aliyundrive.com/s/yyy"),
            }
        )
        links = SeedHubClient(session=session).fetch_quark_links("101", limit=10)
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0]["url"], "https://pan.quark.cn/s/abc123")
        self.assertEqual(links[0]["title"], "夸克转跳")
        self.assertEqual(links[0]["password"], "")
        self.assertEqual(links[1]["url"], "https://pan.quark.cn/s/direct999")
        self.assertEqual(links[1]["title"], "直链夸克")
        self.assertEqual(links[1]["password"], "xyz")
        self.assertTrue(any(g[1].get("allow_redirects") is True for g in session.gets if g[0] == link_start))

    def test_fetch_quark_links_respects_limit(self):
        base = "https://seedhub.cc"
        detail = f"{base}/movies/101/"
        link_start = urljoin(base, "/link_start/?redirect_to=https%3A%2F%2Fpan.quark.cn%2Fs%2Fabc123")
        session = FakeSession(
            {
                detail: FakeResponse(DETAIL_HTML, detail),
                link_start: FakeResponse("", "https://pan.quark.cn/s/abc123"),
            }
        )
        links = SeedHubClient(session=session).fetch_quark_links("101", limit=1)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["url"], "https://pan.quark.cn/s/abc123")


class SeedHubSourceTests(unittest.TestCase):
    def test_source_id_is_seedhub(self):
        self.assertEqual(SeedHubSource().id, "seedhub")

    def test_search_builds_candidates_and_skips_non_quark(self):
        base = "https://seedhub.cc"
        search_url = _search_url("斗破")
        detail = f"{base}/movies/101/"
        link_start = urljoin(base, "/link_start/?redirect_to=https%3A%2F%2Fpan.quark.cn%2Fs%2Fabc123")
        ali_start = urljoin(base, "/link_start/?redirect_to=https://www.aliyundrive.com/s/yyy")
        session = FakeSession(
            {
                search_url: FakeResponse(
                    '<a href="/movies/101/">斗破苍穹</a>',
                    search_url,
                ),
                detail: FakeResponse(DETAIL_HTML, detail),
                link_start: FakeResponse("", "https://pan.quark.cn/s/abc123"),
                ali_start: FakeResponse("", "https://www.aliyundrive.com/s/yyy"),
            }
        )
        source = SeedHubSource(session=session, movie_limit=5, link_limit=10)
        results = source.search("斗破")
        self.assertEqual(len(results), 2)
        self.assertTrue(all(isinstance(r, SearchCandidate) for r in results))
        self.assertEqual(results[0].link, "https://pan.quark.cn/s/abc123")
        self.assertEqual(results[0].title, "夸克转跳")
        self.assertEqual(results[0].source, "seedhub")
        self.assertEqual(results[1].link, "https://pan.quark.cn/s/direct999")
        self.assertEqual(results[1].password, "xyz")
        self.assertTrue(all("pan.quark.cn" in r.link for r in results))

    def test_search_applies_movie_and_link_limits(self):
        base = "https://seedhub.cc"
        search_url = _search_url("kw")
        search_html = "".join(f'<a href="/movies/{i}/">M{i}</a>' for i in range(1, 8))
        pages: dict[str, FakeResponse] = {search_url: FakeResponse(search_html, search_url)}
        for i in range(1, 8):
            detail = f"{base}/movies/{i}/"
            hrefs = "".join(
                f'<a href="https://pan.quark.cn/s/id{i}l{j}">L{j}</a>' for j in range(1, 5)
            )
            pages[detail] = FakeResponse(hrefs, detail)
        source = SeedHubSource(session=FakeSession(pages), movie_limit=2, link_limit=3)
        results = source.search("kw")
        self.assertEqual(len(results), 6)
        links = [r.link for r in results]
        self.assertTrue(all("/s/id1" in u or "/s/id2" in u for u in links))
        self.assertFalse(any("/s/id3" in u for u in links))

    def test_http_error_raises(self):
        url = _search_url("斗破")
        session = FakeSession({url: FakeResponse(SEARCH_HTML, url, status_code=503)})
        with self.assertRaises(SearchSourceError):
            SeedHubClient(session=session).search_movies("斗破", limit=2)

    def test_network_error_raises(self):
        class BoomSession:
            def get(self, url, **kwargs):
                raise TimeoutError("slow")

        with self.assertRaises(SearchSourceError):
            SeedHubClient(session=BoomSession()).search_movies("斗破", limit=2)

    def test_empty_success_does_not_raise(self):
        url = _search_url("无结果")
        session = FakeSession({url: FakeResponse("<html></html>", url)})
        movies = SeedHubClient(session=session).search_movies("无结果", limit=5)
        self.assertEqual(movies, [])

    def test_deadline_exceeded_raises_before_http(self):
        session = FakeSession({})
        client = SeedHubClient(session=session, deadline=time.monotonic() - 1)
        with self.assertRaises(SearchSourceError):
            client.search_movies("斗破", limit=5)
        self.assertEqual(session.gets, [])


if __name__ == "__main__":
    unittest.main()
