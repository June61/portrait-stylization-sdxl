# -*- coding: utf-8 -*-
"""Download Fandol from CTAN and install OTFs for current Windows user."""
from __future__ import annotations

import zipfile
from pathlib import Path

import urllib.request

CTAN_ZIP = "https://mirrors.ctan.org/fonts/fandol.zip"
USER_FONTS = Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts"
CACHE = Path(__file__).resolve().parent / "_fandol_ctan_cache.zip"


def main() -> None:
    USER_FONTS.mkdir(parents=True, exist_ok=True)
    if not CACHE.is_file():
        print("Downloading", CTAN_ZIP)
        urllib.request.urlretrieve(CTAN_ZIP, CACHE)
    with zipfile.ZipFile(CACHE, "r") as z:
        names = [n for n in z.namelist() if n.lower().endswith(".otf")]
        if not names:
            raise SystemExit("No .otf in zip")
        installed = 0
        for n in names:
            data = z.read(n)
            base = Path(n).name
            dest = USER_FONTS / base
            dest.write_bytes(data)
            installed += 1
            print("Installed:", dest)
    print("Done. %d files -> %s" % (installed, USER_FONTS))
    print("Restart Word if it was open.")


if __name__ == "__main__":
    main()
