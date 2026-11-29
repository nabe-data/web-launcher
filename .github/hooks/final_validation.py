import json
import subprocess
from pathlib import Path


def emit(payload: dict[str, str]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def changed_files(root: Path) -> set[str]:
    tracked = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return set(tracked.stdout.splitlines()) | set(untracked.stdout.splitlines())


def needs_validation(files: set[str]) -> bool:
    return any(
        path.lower().endswith(".py") or path.lower() in {"pyproject.toml", "uv.lock"}
        for path in files
    )


def run_check(name: str, arguments: list[str]) -> tuple[str, str] | None:
    try:
        result = subprocess.run(
            ["uv", "run", *arguments],
            capture_output=True,
            text=True,
            timeout=250,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return name, f"検査を実行できませんでした: {error}"

    if result.returncode == 0:
        return None

    output = "\n".join(
        part.strip() for part in (result.stdout, result.stderr) if part.strip()
    )
    return name, output or f"終了コード: {result.returncode}"


def main() -> None:
    try:
        root_result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        )
        root = Path(root_result.stdout.strip())
        files = changed_files(root)
    except (OSError, subprocess.CalledProcessError) as error:
        emit(
            {
                "decision": "block",
                "reason": (
                    "変更ファイルを確認できませんでした。"
                    "検証環境を確認してください。\n"
                    f"{error}"
                ),
            }
        )
        return

    if not needs_validation(files):
        emit({})
        return

    failures = [
        result
        for result in (
            run_check("ruff check", ["ruff", "check", "."]),
            run_check("ruff format --check", ["ruff", "format", "--check", "."]),
            run_check("pyright", ["pyright"]),
            run_check("pytest", ["pytest", "-q"]),
        )
        if result is not None
    ]
    if not failures:
        emit({})
        return

    details = "\n\n".join(f"{name}:\n{output}" for name, output in failures)
    reason = (
        "最終検証に失敗しました。診断を確認して修正し、検証が通るまで続けてください。\n\n"
        + details
    )
    if len(reason) > 8000:
        reason = reason[:8000] + "\n...(出力を省略しました)"
    emit({"decision": "block", "reason": reason})


if __name__ == "__main__":
    main()
