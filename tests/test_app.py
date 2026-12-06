import os
import sys

# tests/ から pytest を実行する際、プロジェクトルートをインポート可能にします
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app


def test_main_registers_peer_pages_with_home_as_default(monkeypatch):
    registered_pages = []
    run_called = []

    def fake_page(path, **kwargs):
        page = {"path": path, **kwargs}
        registered_pages.append(page)
        return page

    class FakeNavigation:
        def run(self):
            run_called.append(True)

    monkeypatch.setattr(app.st, "set_page_config", lambda **kwargs: None)
    monkeypatch.setattr(app.st, "Page", fake_page)
    monkeypatch.setattr(app.st, "navigation", lambda pages: FakeNavigation())

    app.main()

    assert [page["path"] for page in registered_pages] == [
        "app_pages/link_list.py",
        "app_pages/edit.py",
    ]
    assert registered_pages[0]["default"] is True
    assert "default" not in registered_pages[1]
    assert run_called
