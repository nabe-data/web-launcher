import os
import tempfile
import webbrowser
from typing import List, Optional, Tuple

import polars as pl
from polars.exceptions import ComputeError

CSV_DATA_DIRECTORY = os.path.join(os.getcwd(), "user_data")


def _try_read_csv(path: str) -> Optional[pl.DataFrame]:
    """CSVファイルを複数のエンコーディングで読み込みを試みます。

    Args:
        path: CSVファイルのパス

    Returns:
        polars.DataFrame: 読み込みに成功した場合はDataFrame
        None: 全てのエンコーディングで読み込みに失敗した場合

    Note:
        以下のエンコーディングを順に試みます:
        - utf-8
        - shift_jis
    """
    encodings = ("utf-8", "shift_jis")
    for enc in encodings:
        try:
            return pl.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, ComputeError, Exception):
            continue
    return None


def load_csv_files() -> Tuple[List[str], List[pl.DataFrame]]:
    """user_dataフォルダ内のCSVファイル名とデータフレームを返す。

    Returns:
        tuple[list[str], list[pl.DataFrame]]:
            - list[str]: CSVファイル名のリスト
            - list[pl.DataFrame]: 読み込んだDataFrameのリスト。読み込みに失敗した
              ファイルは空のDataFrameとなる

    Note:
        ディレクトリが存在しない場合、空のリストを返す。

        CSVファイルの読み込みは複数のエンコーディングを試みる。
        全て失敗した場合は空のDataFrameをリストに追加する。
    """
    if not os.path.isdir(CSV_DATA_DIRECTORY):
        return [], []

    csv_names = sorted(
        entry.name
        for entry in os.scandir(CSV_DATA_DIRECTORY)
        if entry.is_file() and entry.name.lower().endswith(".csv")
    )
    dataframes: List[pl.DataFrame] = []
    for csv_name in csv_names:
        df = _try_read_csv(os.path.join(CSV_DATA_DIRECTORY, csv_name))
        dataframes.append(df if df is not None else pl.DataFrame())
    return csv_names, dataframes


def save_dataframe(df: pl.DataFrame, csv_file: str) -> Tuple[bool, str]:
    """DataFrame を csv_file に保存し、成功状態とメッセージを返す。

    ディレクトリを作成し、一時ファイル経由で書き出すことで
    書き込みの原子性と Windows での安全な置換を提供します。

    Args:
        df: 保存するDataFrame
        csv_file: 保存先のファイルパス。ディレクトリが存在しない場合は作成する

    Returns:
        tuple[bool, str]:
            - bool: 保存が成功したかどうか
            - str: 成功時は保存完了メッセージ、失敗時はエラーメッセージ

    Note:
        原子的な保存のため、一時ファイルに書き出してから目的のファイルに置換します。
        ファイルシステムの制限やパーミッションの問題で失敗する可能性があります。
        失敗時は一時ファイルを削除します。
    """
    tmp_path = None
    dirpath = os.path.dirname(csv_file)
    try:
        if dirpath and not os.path.exists(dirpath):
            os.makedirs(dirpath, exist_ok=True)

        fd, tmp_path = tempfile.mkstemp(suffix=".tmp", dir=dirpath or None)
        os.close(fd)
        df.write_csv(tmp_path)
        os.replace(tmp_path, csv_file)
        return True, f"{os.path.basename(csv_file)} を保存しました。"
    except Exception as e:
        return False, f"保存に失敗しました: {e}"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                # 削除に失敗しても進行を妨げない
                pass


def open_urls(urls: List[str]) -> List[str]:
    """指定した URL リストを順に開く。

    Args:
        urls: 開くURLのリスト。

    Note:
        - 空のURLはスキップされる
        - 各URLはデフォルトのWebブラウザで開かれる
        - 開けなかったURLはリストとして返される

    Returns:
        list: 開けなかったURLのリスト
    """
    failed: List[str] = []
    for url in urls:
        if url is None:
            continue
        url_str = str(url).strip()
        if not url_str:
            continue
        try:
            webbrowser.open(url_str)
        except Exception:
            failed.append(url_str)
    return failed
