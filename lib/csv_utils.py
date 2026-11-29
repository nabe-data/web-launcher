import logging
import os
import tempfile
from typing import Tuple

import polars as pl
from polars.exceptions import ComputeError

logger = logging.getLogger(__name__)

CSV_DATA_DIRECTORY = os.path.join(os.getcwd(), "user_data")


def _try_read_csv(path: str) -> pl.DataFrame:
    """UTF-8またはShift_JISでCSVを読み込む。失敗時は空のDataFrameを返す。"""
    encodings = ("utf-8", "shift_jis")
    for enc in encodings:
        try:
            return pl.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, ComputeError, Exception):
            continue
    return pl.DataFrame()


def load_csv_files() -> dict[str, pl.DataFrame]:
    """user_data内のCSVをファイル名をキーにした辞書として返す。"""
    if not os.path.isdir(CSV_DATA_DIRECTORY):
        return {}

    csv_names = sorted(
        entry.name
        for entry in os.scandir(CSV_DATA_DIRECTORY)
        if entry.is_file() and entry.name.lower().endswith(".csv")
    )
    return {
        csv_name: _try_read_csv(os.path.join(CSV_DATA_DIRECTORY, csv_name))
        for csv_name in csv_names
    }


def save_dataframe(df: pl.DataFrame, csv_name: str) -> Tuple[bool, str]:
    """DataFrameをuser_data内のCSVとして保存し、成功状態とメッセージを返す。"""
    csv_file = os.path.join(CSV_DATA_DIRECTORY, csv_name)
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
        logger.exception("CSVファイルの保存に失敗しました: %s", csv_file)
        return False, f"保存に失敗しました: {e}"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
