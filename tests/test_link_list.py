import os
import sys

import streamlit as st

# tests/ から pytest を実行する際、プロジェクトルートをインポート可能にします
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import lib.browser_utils as browser_utils


def test_link_list_page_shows_empty_state_without_creating_data_directory(
    tmp_path, run_app
):
    data_directory = tmp_path / "user_data"
    app_test = run_app(data_directory)

    assert not app_test.exception
    assert app_test.warning
    assert not data_directory.exists()


def test_link_list_page_selects_file_and_opens_all_urls(tmp_path, monkeypatch, run_app):
    (tmp_path / "alpha.csv").write_text(
        "NAME,URL\nAlpha,https://alpha.example\n", encoding="utf-8"
    )
    (tmp_path / "beta.csv").write_text(
        "NAME,URL\nBeta,https://beta.example\n", encoding="utf-8"
    )
    opened_urls = []
    monkeypatch.setattr(
        browser_utils, "open_urls", lambda urls: opened_urls.extend(urls) or []
    )

    app_test = run_app(tmp_path)
    assert not app_test.exception
    app_test.radio[0].set_value("beta.csv").run()

    assert not app_test.exception
    assert app_test.header[0].value == "beta.csv"
    assert [(link.value, link.url) for link in app_test.link_button] == [
        ("Beta", "https://beta.example")
    ]

    app_test.button(key="open_all_beta.csv").click().run()

    assert not app_test.exception
    assert opened_urls == ["https://beta.example"]


def test_link_list_page_shows_name_when_url_is_empty(tmp_path, run_app):
    (tmp_path / "links.csv").write_text("NAME,URL\nNo URL,\n", encoding="utf-8")

    app_test = run_app(tmp_path)

    assert not app_test.exception
    assert "No URL" in [element.value for element in app_test.markdown]


def test_link_list_page_uses_fallback_name_when_name_is_missing(tmp_path, run_app):
    (tmp_path / "links.csv").write_text("URL\n\n", encoding="utf-8")

    app_test = run_app(tmp_path)

    assert not app_test.exception
    assert "Unknown" in [element.value for element in app_test.markdown]


def test_link_list_page_guides_user_when_link_button_fails(
    tmp_path, monkeypatch, caplog, run_app
):
    (tmp_path / "links.csv").write_text(
        "NAME,URL\nExample,https://example.com\n", encoding="utf-8"
    )

    def fail_link_button(name, url, width="stretch"):
        raise RuntimeError("link button failed")

    monkeypatch.setattr(st, "link_button", fail_link_button)
    app_test = run_app(tmp_path)

    assert not app_test.exception
    assert [warning.value for warning in app_test.warning] == [
        "リンクを表示できませんでした。ページを再読み込みし、解決しない場合はCSVのURLを確認してください。"
    ]
    assert "リンクの表示に失敗しました" in caplog.text
    assert "link button failed" in caplog.text
