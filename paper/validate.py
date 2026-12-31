"""Validate PDF structure and create inspection sheets from Poppler renders."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from .figures import ROOT


def run(pdf, out):
    out.mkdir(parents=True, exist_ok=True)
    document = PdfReader(pdf)
    source = (ROOT / "paper/Fork.md").read_text()
    ids = [int(n) for n in re.findall(r"^## (\d+)  ", source, flags=re.M)]
    count = len(ids) + 1
    assert ids == list(range(1, count)), ids
    assert len(document.pages) == count
    assert len(document.outline) == count
    extract = []
    for j, page in enumerate(document.pages, 1):
        s = page.extract_text()
        assert "FORK" in s and f"{j:02} / {count}" in s and len(s) > 700, (j, len(s))
        assert "\ufffd" not in s
        extract.append(s)
    text = "\n".join(extract)
    assert "\\n" not in text and "`" not in text
    for phrase in (
        "15.1 mA",
        "16,000 pC",
        "15.28",
        "5.07 mV",
        "1,026",
        "7,109,600,000",
        "17,664",
        "1,152",
        "3.58 mV",
        "361/102",
        "9,900 pC",
        "244",
        "0.299",
        "538",
        "513.08 mV",
        "nonnegative",
        "1/260",
        "0.32",
        "12.26",
        "D-optimal",
        "40 mV",
        "published electrical measurements",
        "25,010,001",
        "70.3125",
        "3256",
        "137",
        "guard",
        "Q = 420",
        "24",
        "1,728",
        "3,312",
        "measurement",
        "75.28%",
    ):
        assert phrase in text, phrase
    links = {
        item.get_object()["/A"]["/URI"]
        for page in document.pages
        for item in page.get("/Annots", [])
        if "/A" in item.get_object() and "/URI" in item.get_object()["/A"]
    }
    want = set(re.findall(r"\]\((https://[^ )]+)\)", (ROOT / "paper/Fork.md").read_text()))
    assert links == want, (links - want, want - links)
    print(len(text), "characters", len(links), "distinct links,", len(document.pages), "pages")
    (out / "extract.txt").write_text(text)
    subprocess.run(
        ["pdftoppm", "-scale-to", "1100", "-png", str(pdf), str(out / "page")], check=True
    )
    for first in range(1, count + 1, 4):
        sheet = Image.new("RGB", (1210, 1660), "#e2e7e9")
        for n in range(4):
            i = first + n
            if i > count:
                break
            with Image.open(out / f"page-{i:02}.png") as page:
                page.thumbnail((590, 810), Image.Resampling.LANCZOS)
                sheet.paste(page, (8 + 605 * (n % 2), 9 + 830 * (n // 2)))
        sheet.save(out / f"sheet-{first:02}.png")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pdf", type=Path, default=ROOT / "paper/Fork.pdf")
    p.add_argument("--out", type=Path, default=ROOT / "work/paper-check")
    a = p.parse_args()
    run(a.pdf, a.out)
