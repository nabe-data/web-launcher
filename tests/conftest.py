import os
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

# tests/ から pytest を実行する際、プロジェクトルートをインポート可能にします
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import lib.csv_utils as csv_utils

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def run_app(monkeypatch):
    def _run_app(data_directory):
        monkeypatch.setattr(csv_utils, "CSV_DATA_DIRECTORY", str(data_directory))
        return AppTest.from_file(str(APP_PATH), default_timeout=10).run()

    return _run_app
