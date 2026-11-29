import logging
import os

import streamlit as st

from lib.browser_utils import open_urls
from lib.csv_utils import CSV_DATA_DIRECTORY, load_csv_files

logger = logging.getLogger(__name__)


def create_link_button(row):
    """NAME/URLを使ってリンクボタンを作成する。"""
    name = row.get("NAME")
    if name is None:
        name = "Unknown"

    url = row.get("URL")
    if url is None or not url:
        st.write(name)
        return

    try:
        st.link_button(name, url, width="stretch")
    except Exception:
        logger.exception("リンクの表示に失敗しました")
        st.warning(
            "リンクを表示できませんでした。ページを再読み込みし、解決しない場合はCSVのURLを確認してください。"
        )


def main():
    # user_data フォルダが無ければ作成しておく（編集/アップロード時に必要）
    try:
        os.makedirs(CSV_DATA_DIRECTORY, exist_ok=True)
    except OSError:
        logger.exception("user_data ディレクトリの作成に失敗しました")
        st.warning(
            "データフォルダーを準備できませんでした。フォルダーへの書き込み権限を確認してから再読み込みしてください。"
        )
    csv_data = load_csv_files()

    if not csv_data:
        st.warning(
            "CSVファイルが見つかりませんでした。編集ページで新規作成やアップロードが可能です。"
        )
        return

    sidebar_options = list(csv_data)
    selected = st.sidebar.radio("表示するファイルを選択", sidebar_options)

    df = csv_data[selected]
    st.header(selected)

    if "URL" not in df.columns:
        st.info("このCSVには 'URL' 列がありません。編集ページで確認してください。")
        return

    if st.button("全て開く", key=f"open_all_{selected}"):
        failed_urls = open_urls(df["URL"].drop_nulls().to_list())
        if failed_urls:
            st.warning(f"開けなかったURL: {failed_urls}")

    for row in df.iter_rows(named=True):
        create_link_button(row)


if __name__ == "__main__":
    main()
