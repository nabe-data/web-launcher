import webbrowser
from typing import List


def open_urls(urls: List[str]) -> List[str]:
    """URLを順に開き、開けなかったURLのリストを返す。"""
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
