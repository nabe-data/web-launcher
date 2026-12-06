import os
import sys

# tests/ から pytest を実行する際、プロジェクトルートをインポート可能にします
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app
import lib.csv_utils as csv_utils
from app_pages import link_list
from app_pages.link_list import create_link_button


def test_create_link_button_with_url(monkeypatch):
    captured = {}

    def fake_link_button(name, url, width="stretch"):
        captured["name"] = name
        captured["url"] = url
        captured["use"] = width

    monkeypatch.setattr(link_list.st, "link_button", fake_link_button)
    row = {"NAME": "N", "URL": "https://x"}
    create_link_button(row)
    assert captured["name"] == "N"
    assert captured["url"] == "https://x"
    assert captured["use"] == "stretch"


def test_create_link_button_no_url(monkeypatch):
    wrote = {}

    def fake_write(msg):
        wrote["msg"] = msg

    monkeypatch.setattr(link_list.st, "write", fake_write)
    row = {"NAME": "N", "URL": ""}
    create_link_button(row)
    assert wrote["msg"] == "N"


def test_create_link_button_no_name(monkeypatch):
    wrote = {}

    def fake_write(msg):
        wrote["msg"] = msg

    monkeypatch.setattr(link_list.st, "write", fake_write)
    row = {"URL": ""}  # NAME is missing
    create_link_button(row)
    assert wrote["msg"] == "Unknown"


def test_create_link_button_exception(monkeypatch, caplog):
    warnings = []

    def fake_link_button(name, url, width="stretch"):
        raise RuntimeError("oops")

    def fake_warning(msg):
        warnings.append(msg)

    monkeypatch.setattr(link_list.st, "link_button", fake_link_button)
    monkeypatch.setattr(link_list.st, "warning", fake_warning)
    row = {"NAME": "N", "URL": "https://x"}
    create_link_button(row)
    assert warnings == [
        "リンクを表示できませんでした。ページを再読み込みし、解決しない場合はCSVのURLを確認してください。"
    ]
    assert "リンクの表示に失敗しました" in caplog.text
    assert "oops" in caplog.text


def test_main_no_files(monkeypatch):

    # Mock load_csv_files to return an empty mapping
    def fake_load():
        return {}

    monkeypatch.setattr(link_list, "load_csv_files", fake_load)
    monkeypatch.setattr(link_list.st, "warning", lambda msg: None)

    # We just want to see if it runs without error when no files are found
    link_list.main()


def test_main_does_not_create_user_data_directory(tmp_path, monkeypatch):
    data_directory = tmp_path / "user_data"
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(data_directory))
    monkeypatch.setattr(link_list.st, "warning", lambda msg: None)

    link_list.main()

    assert not data_directory.exists()


def test_main_with_files(monkeypatch):
    import polars as pl

    def fake_load():
        return {"test.csv": pl.DataFrame({"NAME": ["n"], "URL": ["http://u"]})}

    monkeypatch.setattr(link_list, "load_csv_files", fake_load)
    monkeypatch.setattr(
        link_list.st,
        "sidebar",
        type("Mock", (), {"radio": lambda *args, **kwargs: "test.csv"}),
    )
    monkeypatch.setattr(link_list.st, "header", lambda msg: None)
    monkeypatch.setattr(link_list.st, "button", lambda *args, **kwargs: False)
    # mock create_link_button to avoid deeper streamlit calls
    monkeypatch.setattr(link_list, "create_link_button", lambda row: None)

    link_list.main()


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
