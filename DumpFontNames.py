#!/usr/bin/env python3
r"""Dump every record of an OpenType/TrueType 'name' table.

Works with .ttf, .otf and .ttc/.otc collections.  Unlike most font viewers this
prints *all* platform/language records, not just the one name the current UI
happens to show.

Examples
--------
    python DumpFontNames.py C:\Windows\Fonts\msyh.ttc
    python DumpFontNames.py C:\Windows\Fonts\msyh.ttc --face 0 --ids 1,4,6,16
    python DumpFontNames.py "C:\Windows\Fonts\*.ttf" --csv names.csv
    python DumpFontNames.py "C:\Downloads\*.ttf" --rename
    python DumpFontNames.py "C:\Downloads\msyh.ttc" --rename --rename-ttc first --dry-run

Requires fontTools:  pip install fonttools
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import re
import sys
import unicodedata

try:
    from fontTools.ttLib import TTCollection, TTFont
except ImportError:
    sys.exit("fontTools is required:  pip install fonttools")

NAME_IDS = {
    0: "Copyright",
    1: "Family (GDI)",
    2: "Subfamily",
    3: "Unique ID",
    4: "Full name",
    5: "Version",
    6: "PostScript name",
    7: "Trademark",
    8: "Manufacturer",
    9: "Designer",
    10: "Description",
    11: "Vendor URL",
    12: "Designer URL",
    13: "License",
    14: "License URL",
    16: "Typographic family",
    17: "Typographic subfamily",
    18: "Compatible full",
    19: "Sample text",
    20: "PostScript CID",
    21: "WWS family",
    22: "WWS subfamily",
    23: "Light background palette",
    24: "Dark background palette",
    25: "Variations prefix",
}

PLATFORMS = {0: "Unicode", 1: "Macintosh", 2: "ISO", 3: "Windows"}
ENCODINGS = {
    (0, 3): "Unicode BMP",
    (0, 4): "Unicode full",
    (3, 0): "Symbol",
    (3, 1): "Unicode BMP",
    (3, 10): "Unicode full",
}
LANGUAGES = {
    0x0401: "ar-SA", 0x0404: "zh-TW", 0x0405: "cs-CZ", 0x0406: "da-DK",
    0x0407: "de-DE", 0x0409: "en-US", 0x040A: "es-ES", 0x040B: "fi-FI",
    0x040C: "fr-FR", 0x040D: "he-IL", 0x040E: "hu-HU", 0x040F: "is-IS",
    0x0410: "it-IT", 0x0411: "ja-JP", 0x0412: "ko-KR", 0x0413: "nl-NL",
    0x0414: "nb-NO", 0x0415: "pl-PL", 0x0416: "pt-BR", 0x0418: "ro-RO",
    0x0419: "ru-RU", 0x041D: "sv-SE", 0x041F: "tr-TR", 0x0422: "uk-UA",
    0x0429: "fa-IR", 0x0804: "zh-CN", 0x0809: "en-GB", 0x0816: "pt-PT",
    0x0C04: "zh-HK",
}

# Windows does not allow these as a file name stem, even with an extension.
RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}

# Subfamily names that should not be appended to the family name.
STYLE_NOISE = {
    "regular", "normal", "standard", "book", "roman",
    "标准", "常规", "普通", "正常",
}


def name_label(name_id: int) -> str:
    if name_id in NAME_IDS:
        return NAME_IDS[name_id]
    if 256 <= name_id <= 32767:
        return "Font-specific"
    return ""


def lang_label(lang_id: int) -> str:
    name = LANGUAGES.get(lang_id)
    return f"0x{lang_id:04X} {name}" if name else f"0x{lang_id:04X}"


def records(font, ids=None, langs=None):
    for rec in sorted(font["name"].names, key=lambda r: (r.nameID, r.platformID, r.langID)):
        if ids and rec.nameID not in ids:
            continue
        if langs and rec.langID not in langs:
            continue
        try:
            value = rec.toUnicode()
        except Exception:
            value = repr(rec.string)
        yield rec, value


def one(font, name_id: int, lang_id: int, platform_id: int = 3) -> str:
    for rec in font["name"].names:
        if rec.nameID == name_id and rec.platformID == platform_id and rec.langID == lang_id:
            try:
                return rec.toUnicode()
            except Exception:
                return ""
    return ""


def load_faces(path: str):
    if path.lower().endswith((".ttc", ".otc")):
        collection = TTCollection(path)
        return collection, collection.fonts
    font = TTFont(path)
    return font, [font]


def best_family_name(font) -> str:
    """Return the most portable family name, preferring Simplified Chinese."""
    for name_id, lang_id in (
        (1, 0x0804),   # GDI family, zh-CN
        (1, 0x0409),   # GDI family, en-US
        (16, 0x0804),  # typographic family, zh-CN
        (16, 0x0409),  # typographic family, en-US
        (4, 0x0804),   # full name, zh-CN
        (4, 0x0409),   # full name, en-US
        (6, 0x0409),   # PostScript name
    ):
        value = one(font, name_id, lang_id).strip()
        if value:
            return value

    # Mac-only or unusually tagged fonts: take the first family-ish record.
    for rec in sorted(font["name"].names, key=lambda r: (r.nameID, r.platformID, r.langID)):
        if rec.nameID in (1, 16, 4):
            try:
                value = rec.toUnicode().strip()
            except Exception:
                continue
            if value:
                return value
    return ""


def compose_base_name(font) -> str:
    """Family name plus a non-regular subfamily (e.g. 'Arial Bold')."""
    base = best_family_name(font)
    if not base:
        return ""

    sub = (one(font, 2, 0x0804) or one(font, 2, 0x0409)).strip()
    if sub:
        folded = sub.casefold()
        if folded not in STYLE_NOISE and folded not in base.casefold():
            base = f"{base} {sub}"
    return base


def sanitize_filename(name: str, max_len: int = 120) -> str:
    """Make a Windows-safe file name stem."""
    name = unicodedata.normalize("NFC", name)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")

    if not name:
        name = "font"
    if name.split(".")[0].upper() in RESERVED_NAMES:
        name = "_" + name
    if len(name) > max_len:
        name = name[:max_len].rstrip(". ")
    return name or "font"


def _font_dirs():
    dirs = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    return dirs


def installed_font_paths() -> set[str]:
    """Full paths of fonts registered in HKLM/HKCU (best effort)."""
    paths: set[str] = set()
    try:
        import winreg
    except ImportError:
        return paths

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        key_name = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
        try:
            with winreg.OpenKey(hive, key_name) as key:
                count = winreg.QueryInfoKey(key)[1]
                for index in range(count):
                    try:
                        _, value, _ = winreg.EnumValue(key, index)
                    except OSError:
                        continue
                    if not isinstance(value, str) or not value:
                        continue
                    value = os.path.expandvars(value)
                    if os.path.isabs(value):
                        paths.add(os.path.normcase(os.path.abspath(value)))
                    else:
                        for folder in _font_dirs():
                            paths.add(os.path.normcase(os.path.abspath(os.path.join(folder, value))))
        except OSError:
            continue
    return paths


def is_installed_font(path: str, installed: set[str]) -> bool:
    full = os.path.normcase(os.path.abspath(path))
    if full in installed:
        return True
    for folder in _font_dirs():
        folder = os.path.normcase(os.path.abspath(folder))
        if full == folder or full.startswith(folder + os.sep):
            return True
    return False


def _unique_target(path: str, base: str, suffix: str) -> str:
    folder = os.path.dirname(path)
    target = os.path.join(folder, base + suffix)
    me = os.path.normcase(os.path.abspath(path))
    if not os.path.exists(target) or os.path.normcase(os.path.abspath(target)) == me:
        return target

    for number in range(2, 1000):
        candidate = os.path.join(folder, f"{base} ({number}){suffix}")
        if not os.path.exists(candidate):
            return candidate
    return os.path.join(folder, f"{base} ({os.getpid()}){suffix}")


def _log_rename(log_path: str, old: str, new: str, status: str) -> None:
    new_file = not os.path.exists(log_path)
    with open(log_path, "a", encoding="utf-8-sig" if new_file else "utf-8", newline="") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["old", "new", "status"])
        writer.writerow([old, new, status])


def _try_log(log_path: str, old: str, new: str, status: str) -> None:
    if not log_path:
        return
    try:
        _log_rename(log_path, old, new, status)
    except OSError as exc:
        print(f"[rename] log failed: {exc}", file=sys.stderr)


def rename_one(path: str, faces, args, installed: set[str]) -> None:
    """Rename one font file to its family name (Chinese preferred)."""
    if is_installed_font(path, installed):
        if not args.force:
            print(f"[rename] skip: installed/system font, refusing to rename: {path}")
            print("[rename] hint: uninstall it first, or use --force (may break the installation)")
            return
        print(f"[rename] WARNING: installed/system font, forced rename: {path}")

    bases = []
    seen = set()
    for font in faces:
        base = compose_base_name(font)
        if base and base.casefold() not in seen:
            seen.add(base.casefold())
            bases.append(base)

    if not bases:
        print("[rename] skip: no usable family name")
        return

    if len(bases) > 1:
        if args.rename_ttc == "skip":
            preview = " / ".join(bases[:5])
            if len(bases) > 5:
                preview += " / ..."
            print(f"[rename] skip: {len(bases)} different names in this collection: {preview}")
            print("[rename] hint: use --rename-ttc first or --rename-ttc join")
            return
        if args.rename_ttc == "first":
            base = bases[0]
        else:
            base = " & ".join(bases[:3])
            if len(bases) > 3:
                base += f" 等{len(bases)}个"
    else:
        base = bases[0]

    base = sanitize_filename(base)
    suffix = os.path.splitext(path)[1].lower() or ".ttf"
    target = _unique_target(path, base, suffix)

    if os.path.normcase(os.path.abspath(target)) == os.path.normcase(os.path.abspath(path)):
        print(f"[rename] unchanged: {os.path.basename(path)}")
        return

    if args.dry_run:
        print(f"[rename] DRY-RUN: {os.path.basename(path)} -> {os.path.basename(target)}")
        return

    try:
        os.rename(path, target)
    except OSError as exc:
        print(f"[rename] FAILED: {os.path.basename(path)} -> {os.path.basename(target)}: {exc}")
        _try_log(args.rename_log, path, target, "failed")
        return

    print(f"[rename] {os.path.basename(path)} -> {os.path.basename(target)}")
    _try_log(args.rename_log, path, target, "renamed")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print all name-table records of a font file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("fonts", nargs="+", help="font file(s); wildcards are expanded")
    parser.add_argument("--face", type=int, default=None,
                        help="TTC face index to dump (default: every face)")
    parser.add_argument("--ids", default=None,
                        help="comma-separated name IDs to show, e.g. 1,4,6,16")
    parser.add_argument("--langs", default=None,
                        help="comma-separated language IDs to show, e.g. 0x409,0x804")
    parser.add_argument("--csv", metavar="FILE", default=None,
                        help="also write every record to a UTF-8 CSV file")
    parser.add_argument("--rename", action="store_true",
                        help="rename each font file to its family name (Chinese name preferred)")
    parser.add_argument("--dry-run", action="store_true",
                        help="with --rename, only print the planned names")
    parser.add_argument("--rename-ttc", choices=("skip", "first", "join"), default="first",
                        help="what to do when a TTC contains several different families (default: first)")
    parser.add_argument("--force", action="store_true",
                        help="allow renaming installed/system fonts (dangerous)")
    parser.add_argument("--rename-log", metavar="FILE", default=None,
                        help="append old/new names to a CSV log")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="suppress the per-record table (summary and rename results only)")
    args = parser.parse_args()

    if args.dry_run:
        args.rename = True

    ids = {int(x, 0) for x in args.ids.split(",")} if args.ids else None
    langs = {int(x, 0) for x in args.langs.split(",")} if args.langs else None
    installed = installed_font_paths() if args.rename else set()

    paths = []
    for pattern in args.fonts:
        matches = glob.glob(pattern)
        paths.extend(matches if matches else [pattern])

    csv_rows = []
    for path in paths:
        if not os.path.isfile(path):
            print(f"!! not found: {path}", file=sys.stderr)
            continue

        collection, faces = load_faces(path)
        try:
            print("=" * 78)
            print(f"File: {path}  ({os.path.getsize(path):,} bytes, {len(faces)} face(s))")
            for index, font in enumerate(faces):
                if args.face is not None and index != args.face:
                    continue

                print(f"\n--- face {index} ---")
                print("GDI en : " + (one(font, 1, 0x0409) or "-"))
                print("GDI zh : " + (one(font, 1, 0x0804) or "-"))
                print("Typo   : " + (one(font, 16, 0x0409) or "-"))
                print("Full   : " + (one(font, 4, 0x0409) or "-"))
                print("PS     : " + (one(font, 6, 0x0409) or "-"))
                print()

                for rec, value in records(font, ids, langs):
                    if args.csv:
                        csv_rows.append([
                            path, index, rec.nameID,
                            name_label(rec.nameID),
                            rec.platformID,
                            PLATFORMS.get(rec.platformID, ""),
                            rec.platEncID,
                            ENCODINGS.get((rec.platformID, rec.platEncID), ""),
                            f"0x{rec.langID:04X}",
                            LANGUAGES.get(rec.langID, ""),
                            value.replace("\r", " ").replace("\n", " "),
                        ])
                    if not args.quiet:
                        print(f"ID {rec.nameID:<3} {name_label(rec.nameID):<22} "
                              f"platform {rec.platformID} enc {rec.platEncID:<2} "
                              f"lang {lang_label(rec.langID):<12} {value}")

            if args.rename:
                rename_one(path, faces, args, installed)
        finally:
            close = getattr(collection, "close", None)
            if close:
                close()

    if args.csv:
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["file", "face", "nameID", "nameID label",
                             "platformID", "platform", "encodingID", "encoding",
                             "langID", "language", "value"])
            writer.writerows(csv_rows)
        print(f"Wrote {len(csv_rows)} records to {args.csv}")

    return 0


if __name__ == "__main__":
    # Keep the console code page happy when output is piped/redirected.
    if not sys.stdout.isatty():
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    raise SystemExit(main())
