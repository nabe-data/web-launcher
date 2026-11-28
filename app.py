import streamlit as st


def main():
    st.set_page_config(page_title="web-launcher", page_icon="📂")
    pages = [
        st.Page(
            "app_pages/link_list.py",
            title="リンク一覧",
            icon=":material/link:",
            help="CSVに登録したリンクを表示し、選択したファイルのURLを開きます。",
            default=True,
        ),
        st.Page(
            "app_pages/edit.py",
            title="編集",
            icon=":material/edit:",
            help="既存CSVの編集や、新しいCSVの作成やアップロードを行います。",
        ),
    ]
    st.navigation(pages).run()


if __name__ == "__main__":
    main()
