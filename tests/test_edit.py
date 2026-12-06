import os
import sys

# tests/ から pytest を実行する際、プロジェクトルートをインポート可能にします
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import lib.csv_utils as csv_utils


def _open_edit_page(app_test):
    app_test.switch_page("app_pages/edit.py").run()
    assert not app_test.exception


def test_edit_page_saves_data_editor_changes(tmp_path, run_app):
    csv_path = tmp_path / "links.csv"
    csv_path.write_text("NAME,URL\nOriginal,https://example.com\n", encoding="utf-8")

    app_test = run_app(tmp_path)
    _open_edit_page(app_test)
    app_test.session_state["editor_links.csv"] = {
        "edited_rows": {0: {"NAME": "Updated"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app_test.button(key="save_links.csv").click().run()

    assert not app_test.exception
    assert "Updated" in csv_path.read_text(encoding="utf-8")


def test_edit_page_creates_csv(tmp_path, run_app):
    app_test = run_app(tmp_path)
    _open_edit_page(app_test)
    app_test.text_input(key="create_new_name").set_value("created.csv")
    app_test.button(key="create_button").click().run()

    assert not app_test.exception
    assert (tmp_path / "created.csv").read_text(encoding="utf-8").splitlines() == [
        "NAME,URL"
    ]


def test_edit_page_uploads_csv_without_reprocessing_and_accepts_next_upload(
    tmp_path, run_app
):
    app_test = run_app(tmp_path)
    _open_edit_page(app_test)
    app_test.file_uploader(key="sidebar_upload").upload(
        "uploaded.csv", b"NAME,URL\nUploaded,https://uploaded.example\n"
    ).run()

    assert not app_test.exception
    uploaded_path = tmp_path / "uploaded.csv"
    assert uploaded_path.read_text(encoding="utf-8").splitlines() == [
        "NAME,URL",
        "Uploaded,https://uploaded.example",
    ]

    app_test.file_uploader(key="sidebar_upload").upload(
        "uploaded.csv", b"NAME,URL\nUpdated,https://updated.example\n"
    ).run()

    assert not app_test.exception
    assert uploaded_path.read_text(encoding="utf-8").splitlines() == [
        "NAME,URL",
        "Updated,https://updated.example",
    ]


def test_edit_page_displays_save_error(tmp_path, monkeypatch, run_app):
    csv_path = tmp_path / "links.csv"
    original = "NAME,URL\nOriginal,https://example.com\n"
    csv_path.write_text(original, encoding="utf-8")
    monkeypatch.setattr(
        csv_utils, "save_dataframe", lambda df, path: (False, "write failed")
    )

    app_test = run_app(tmp_path)
    _open_edit_page(app_test)
    app_test.session_state["editor_links.csv"] = {
        "edited_rows": {0: {"NAME": "Updated"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app_test.button(key="save_links.csv").click().run()

    assert not app_test.exception
    assert [error.value for error in app_test.error] == [
        "保存できませんでした。ファイル名と保存先への書き込み権限を確認してください。"
    ]
    assert csv_path.read_text(encoding="utf-8") == original


def test_edit_page_validates_new_csv_name(tmp_path, run_app):
    (tmp_path / "exists.csv").write_text("NAME,URL\n", encoding="utf-8")
    app_test = run_app(tmp_path)
    _open_edit_page(app_test)

    app_test.text_input(key="create_new_name").set_value("")
    app_test.button(key="create_button").click().run()

    assert not app_test.exception
    assert [error.value for error in app_test.error] == [
        "ファイル名を入力してください。"
    ]

    app_test.text_input(key="create_new_name").set_value("exists.csv")
    app_test.button(key="create_button").click().run()

    assert not app_test.exception
    assert [error.value for error in app_test.error] == [
        "同名ファイルが既に存在します。"
    ]
