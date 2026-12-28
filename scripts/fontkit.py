"""What new-font.py and build.py share: fetching an archive and reading the fonts in it."""

import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

FONT_SUFFIXES = {".ttf", ".otf", ".ttc", ".otc"}

# fontconfig's own numbers. A font with Chinese, Japanese or Korean is "dual":
# those characters are exactly two Latin cells wide, which is what a terminal draws.
MONOSPACED = {"90": "dual width", "100": "monospaced", "110": "character cell"}


def fail(message):
    sys.exit(f"error: {message}")


def package_id(name):
    return f"wiki.qaq.igvt-font-{name}"


def load(repository):
    return json.loads((repository / "font.json").read_text(encoding="utf-8"))


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def download(url, directory):
    if not url.startswith("https://"):
        fail(f"{url} is not an https URL")
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / url.rsplit("/", 1)[1]
    partial = archive.with_name(archive.name + ".part")
    with urllib.request.urlopen(url) as response, partial.open("wb") as file:
        shutil.copyfileobj(response, file)
    return partial.replace(archive)


def unpack(archive, directory):
    shutil.rmtree(directory, ignore_errors=True)
    directory.mkdir(parents=True)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as file:
            file.extractall(directory)
    elif tarfile.is_tarfile(archive):
        with tarfile.open(archive) as file:
            file.extractall(directory, filter="data")
    else:
        fail(f"{archive.name} is neither a zip nor a tar archive")


def faces(path):
    """(family, style, spacing) of every face in a font file."""
    scan = subprocess.run(
        ["fc-scan", "--format", "%{family[0]}\t%{style[0]}\t%{spacing}\n", str(path)],
        capture_output=True, text=True, check=True,
    )
    found = [tuple(line.split("\t")) for line in scan.stdout.splitlines() if line.strip()]
    if not found:
        fail(f"{path.name} holds no font that fontconfig can read")
    return found
