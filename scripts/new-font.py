#!/usr/bin/env python3
"""Make a font repository from the archive its project publishes."""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from fontkit import FONT_SUFFIXES, MONOSPACED, download, faces, fail, sha256, unpack

KIT = Path(__file__).resolve().parent.parent
STYLES = ["Regular", "Bold", "Italic", "Bold Italic"]
LICENSE_NAMES = ("license", "licence", "ofl", "copying")


def choose(unpacked, family):
    """The file of each style a terminal uses. Without a family, the archive must hold just one."""
    found = {}
    for path in sorted(unpacked.rglob("*")):
        if path.suffix.lower() not in FONT_SUFFIXES or path.name.startswith("._"):
            continue
        for own, style, spacing in faces(path):
            style = {"Oblique": "Italic", "Bold Oblique": "Bold Italic"}.get(style, style)
            if spacing in MONOSPACED and style in STYLES:
                found.setdefault(own, {}).setdefault(style, path)
    if not found:
        fail("the archive holds no monospaced font in a regular, bold or italic style")
    if family is None and len(found) > 1:
        fail("the archive holds several families, choose one with --family: " + ", ".join(sorted(found)))
    family = family or next(iter(found))
    if "Regular" not in found.get(family, {}):
        fail(f"there is no regular {family!r}; the archive holds: " + ", ".join(sorted(found)))
    return family, [found[family][style] for style in STYLES if style in found[family]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="https URL of a zip or tar archive, of one fixed version")
    parser.add_argument("--name", required=True, help="short name, such as maple-mono-cn")
    parser.add_argument("--version", required=True, help="the font's version as its project writes it, such as 7.9")
    parser.add_argument("--homepage", required=True, help="the font project's page")
    parser.add_argument("--author", required=True, help="who made the font")
    parser.add_argument("--license", required=True, help="SPDX identifier, such as OFL-1.1")
    parser.add_argument("--summary", required=True, help="one line about the font, without a full stop")
    parser.add_argument("--minimum-app", required=True, help="oldest iGhostVT that loads fonts, such as 1.7.7-479")
    parser.add_argument("--family", help="which family, when the archive holds several")
    parser.add_argument("--output", type=Path, help="where to make it (default: beside this kit)")
    options = parser.parse_args()

    numbers = options.version.split(".")
    if len(numbers) > 3 or not all(number.isdecimal() for number in numbers):
        fail(f"{options.version} is not a version of up to three numbers")

    repository = (options.output or KIT.parent / f"igvt-font-{options.name}").resolve()
    if repository.exists():
        fail(f"{repository} already exists")

    with tempfile.TemporaryDirectory() as temporary:
        archive = download(options.url, Path(temporary) / "download")
        unpacked = Path(temporary) / "unpacked"
        unpack(archive, unpacked)
        family, fonts = choose(unpacked, options.family)
        license_file = next(
            (path for path in sorted(unpacked.rglob("*"))
             if path.is_file() and path.name.lower().startswith(LICENSE_NAMES)), None)

        shutil.copytree(KIT / "template", repository)
        subprocess.run([KIT / "scripts/render-icon.sh", fonts[0], repository / "docs"], check=True)
        font = {
            "name": options.name,
            "title": family,
            "family": family,
            "version": options.version,
            "packageVersion": ".".join((numbers + ["0", "0"])[:3]),
            "minimumApp": options.minimum_app,
            "summary": options.summary,
            "description": [
                f"{family} for the iGhostVT terminal. After installing it, open",
                "iGhostVT's Settings and choose it under Font.",
            ],
            "author": options.author,
            "homepage": options.homepage,
            "source": {"url": options.url, "sha256": sha256(archive)},
            "fonts": [str(path.relative_to(unpacked)) for path in fonts],
            "license": options.license,
            "licenseFile": str(license_file.relative_to(unpacked)) if license_file else "FONT-LICENSE.txt",
        }

    (repository / "font.json").write_text(json.dumps(font, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for path in (repository / "README.md", repository / "docs/index.html"):
        text = path.read_text(encoding="utf-8")
        for key in ("name", "title", "summary", "homepage", "author"):
            text = text.replace(f"@{key.upper()}@", font[key])
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(repository)], check=True)

    print(f"{repository}: {family}, " + ", ".join(path.name for path in fonts))
    if license_file is None:
        print("The archive has no license. Save the project's own as FONT-LICENSE.txt before building.")


if __name__ == "__main__":
    main()
