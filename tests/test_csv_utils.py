import os
import sys

import polars as pl

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import lib.csv_utils as csv_utils
from lib.csv_utils import _try_read_csv, load_csv_files, save_dataframe


def test_try_read_csv_utf8(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("col1,col2\n1,2\n", encoding="utf-8")
    df = _try_read_csv(str(p))
    assert df is not None
    assert list(df.columns) == ["col1", "col2"]


def test_try_read_csv_shiftjis(tmp_path, monkeypatch):
    p = tmp_path / "sjis.csv"
    p.write_bytes("名前,URL\nあい,https://example.com\n".encode("shift_jis"))
    monkeypatch.syspath_prepend(
        os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    )
    df = _try_read_csv(str(p))
    assert df is not None
    assert "名前" in df.columns


def test_load_csv_files_nonexistent(tmp_path, monkeypatch):
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(tmp_path / "noexist"))
    assert load_csv_files() == {}


def test_load_csv_files_with_files(tmp_path, monkeypatch):
    dirp = tmp_path
    f1 = dirp / "1.csv"
    f1.write_text("A,B\n1,2\n", encoding="utf-8")
    f2 = dirp / "bad.csv"
    f2.write_bytes(b"\xff\xff")
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(dirp))
    csv_data = load_csv_files()
    assert list(csv_data) == ["1.csv", "bad.csv"]
    assert csv_data["1.csv"].height == 1
    assert csv_data["bad.csv"].is_empty()


def test_save_dataframe(tmp_path, monkeypatch):
    df = pl.DataFrame({"a": [1, 2]})
    data_directory = tmp_path / "user_data"
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(data_directory))
    ok, msg = save_dataframe(df, "out.csv")
    assert ok is True
    assert isinstance(msg, str) and msg
    out = data_directory / "out.csv"
    assert out.exists()
    df2 = pl.read_csv(str(out))
    assert list(df2.columns) == ["a"]
    assert df2.height == 2


def test_save_dataframe_fail(tmp_path, monkeypatch, caplog):
    df = pl.DataFrame({"a": [1]})
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(tmp_path))

    def fake_write_csv(self, path):
        raise RuntimeError("write fail")

    monkeypatch.setattr(pl.DataFrame, "write_csv", fake_write_csv)
    ok, msg = save_dataframe(df, "out.csv")
    assert ok is False
    assert "保存に失敗しました" in msg
    assert "CSVファイルの保存に失敗しました" in caplog.text
    assert "write fail" in caplog.text


def test_save_dataframe_cleanup_fail(tmp_path, monkeypatch):
    df = pl.DataFrame({"a": [1]})
    monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(tmp_path))

    def fake_remove(path):
        raise RuntimeError("remove fail")

    monkeypatch.setattr(os, "remove", fake_remove)

    def fake_replace(src, dst):
        raise RuntimeError("replace fail")

    monkeypatch.setattr(os, "replace", fake_replace)

    ok, msg = save_dataframe(df, "out.csv")
    assert ok is False
