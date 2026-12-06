import logging
import os
from typing import Any, Union

import polars as pl
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from lib.csv_utils import CSV_DATA_DIRECTORY, load_csv_files, save_dataframe

logger = logging.getLogger(__name__)


def _show_save_error(container: Union[DeltaGenerator, Any]) -> None:
    container.error(
        "保存できませんでした。ファイル名と保存先への書き込み権限を確認してください。"
    )


def handle_edit_mode() -> None:
    """CSVファイルの編集UIを表示する。"""
    csv_data = load_csv_files()

    if not csv_data:
        st.warning(
            "CSVファイルが見つかりませんでした。サイドバーから新規作成やアップロードが可能です。"
        )

    for csv_name, df in csv_data.items():
        st.subheader(csv_name)

        if "NAME" not in df.columns:
            df = df.with_columns(pl.lit("").alias("NAME"))
            # 「NAME」列を先頭に移動
            cols = df.columns
            new_order = ["NAME"] + [c for c in cols if c != "NAME"]
            df = df.select(new_order)

        if "URL" not in df.columns:
            df = df.with_columns(pl.lit("").alias("URL"))

        edit_df = st.data_editor(
            df, num_rows="dynamic", width="stretch", key=f"editor_{csv_name}"
        )

        if st.button("保存する", key=f"save_{csv_name}"):
            # PyrightがPolarsとPandasを誤認するため、型チェックを抑制
            success, msg = save_dataframe(edit_df, csv_name)  # type: ignore
            if success:
                # 保存完了メッセージをセッションに入れてからリロードする
                # （リロード後にトースト表示）
                st.session_state["save_toast"] = msg
                st.rerun()
            else:
                _show_save_error(st)


def handle_create_mode(container: Union[DeltaGenerator, Any] = st) -> None:
    """新規CSVファイル作成用のUIを表示する。"""
    new_name = container.text_input("新規作成（例: new.csv）", key="create_new_name")
    if not container.button("作成", key="create_button"):
        return

    if not new_name:
        container.error("ファイル名を入力してください。")
        return

    if os.path.exists(os.path.join(CSV_DATA_DIRECTORY, new_name)):
        container.error("同名ファイルが既に存在します。")
        return

    new_df = pl.DataFrame(schema={"NAME": pl.Utf8, "URL": pl.Utf8})
    success, msg = save_dataframe(new_df, new_name)
    if success:
        st.session_state["save_toast"] = "新しいCSVファイルを追加しました"
        st.rerun()
    else:
        _show_save_error(container)


def handle_upload_mode(container: Union[DeltaGenerator, Any] = st) -> None:
    """CSVファイルアップロード用のUIを表示する。"""
    uploaded = container.file_uploader(
        "アップロード", type=["csv"], key="sidebar_upload"
    )
    if uploaded is None or uploaded.file_id == st.session_state.get("uploaded_file_id"):
        return

    try:
        new_df = pl.read_csv(uploaded)
        success, msg = save_dataframe(new_df, uploaded.name)
        if success:
            st.session_state["uploaded_file_id"] = uploaded.file_id
            st.session_state["save_toast"] = "CSVファイルをアップロードしました"
            st.rerun()
        else:
            _show_save_error(container)
    except Exception:
        logger.exception("CSVのアップロード中にエラーが発生しました")
        container.error(
            "CSVを読み込めませんでした。CSV形式や文字コードを確認して、再度アップロードしてください。"
        )


def main():

    # 保存によるリロード後に表示するトーストがセッションに残っていれば表示して消す
    if st.session_state.get("save_toast"):
        st.toast(st.session_state["save_toast"])
        del st.session_state["save_toast"]

    # 編集画面をメインに表示
    st.subheader("CSVファイルを編集")
    handle_edit_mode()

    # 新規作成/アップロードUIはサイドバーに表示
    st.sidebar.write("CSVファイルを追加")
    handle_create_mode(container=st.sidebar)
    handle_upload_mode(container=st.sidebar)


if __name__ == "__main__":
    main()
