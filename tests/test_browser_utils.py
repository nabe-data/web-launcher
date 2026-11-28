from lib.browser_utils import open_urls


def test_open_urls(monkeypatch):
    called = []

    def fake_open(url):
        if "bad" in url:
            raise Exception("boom")
        called.append(url)
        return True

    monkeypatch.setattr("webbrowser.open", fake_open)
    urls = ["https://ok", "bad://url", "", None]
    failed = open_urls(urls)
    assert "bad://url" in failed
    assert "https://ok" in called
