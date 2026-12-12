"""PyInstaller entry point for the portable DumpFontNames.exe.

Keeps the console window open after a drag-and-drop run so the table can be
read.  Set DUMPFONT_NOPAUSE=1 to suppress the prompt (for scripts).
"""
import os
import sys

if not sys.stdout.isatty():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import DumpFontNames


def _pause() -> None:
    if os.environ.get("DUMPFONT_NOPAUSE") == "1":
        return
    if not sys.stdin or not sys.stdin.isatty():
        return
    try:
        sys.stderr.write("\nPress Enter to close...")
        sys.stderr.flush()
        input()
        sys.stderr.write("\n")
    except (EOFError, KeyboardInterrupt):
        pass


def _run() -> int:
    try:
        return DumpFontNames.main()
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 1
    except Exception:
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    code = _run()
    _pause()
    raise SystemExit(code)
