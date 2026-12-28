#!/usr/bin/env python3
"""Build the font repository in the current directory: its .igvtfont bundle, and a rootless and a roothide package of it.

Everything comes from its font.json. The packages, SHA256SUMS and release-notes.md land in build/packages.
FORMAT.md describes the bundle.
"""

import argparse
import hashlib
import plistlib
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from fontkit import FONT_SUFFIXES, MONOSPACED, download, faces, fail, load, package_id, sha256, unpack

FORMAT_VERSION = 1
MANIFEST = "manifest.plist"
LICENSE = "LICENSE.txt"
REQUIRED = {"FormatVersion": int, "Identifier": str, "Family": str, "Version": str, "Files": list}

# The architecture names the bootstrap's layout, not a CPU. Paths of a roothide
# package are relative to the root that the bootstrap picks, so they have no prefix.
LAYOUTS = {"iphoneos-arm64": "/var/jb", "iphoneos-arm64e": ""}

CONTROL = """\
Package: {package}
Name: {title}
Version: {packageVersion}
Architecture: {architecture}
Description: {summary}
{description}
Icon: https://owngoal-dev.github.io/igvt-font-{name}/icon.png
Depiction: https://owngoal-dev.github.io/igvt-font-{name}/
Homepage: {homepage}
Maintainer: OwnGoal Studio <not-gonna-reply@owngoal.dev>
Author: {author}
Section: Fonts
Priority: optional
Depends: wiki.qaq.ighostvt (>= {minimumApp})
Installed-Size: {installed_size}
"""

NOTES = """\
{title} for [iGhostVT](https://github.com/owngoal-dev/iGhostVT). {summary}.

| Your bootstrap | Download |
| --- | --- |
| rootless | `{package}_{packageVersion}_iphoneos-arm64.deb` |
| roothide | `{package}_{packageVersion}_iphoneos-arm64e.deb` |

Needs iGhostVT {minimumApp} or later. Choose the font in iGhostVT's Settings, under Font.

The fonts are the unmodified files of [the original project]({homepage}). Verify your download against `SHA256SUMS`.
"""


def check_configuration(font):
    patterns = {
        "name": r"[a-z0-9]+(-[a-z0-9]+)*",
        "version": r"\d\S*",
        "packageVersion": r"\d+\.\d+\.\d+(-\d+)?",
        "minimumApp": r"\d+\.\d+\.\d+-\d+",
        "homepage": r"https://\S+",
        "title": r"[^\n]+",
        "summary": r"[^\n]+[^.\n]",
        "author": r"[^\n]+",
        "license": r"\S+",
    }
    for key, pattern in patterns.items():
        if not re.fullmatch(pattern, font[key]):
            fail(f"font.json: {key} is {font[key]!r}, which does not match {pattern}")


def make_bundle(font, repository, build):
    """The .igvtfont directory that every package installs."""
    archive = build / "download" / font["source"]["url"].rsplit("/", 1)[1]
    if not archive.exists() or sha256(archive) != font["source"]["sha256"]:
        archive = download(font["source"]["url"], build / "download")
    if (actual := sha256(archive)) != font["source"]["sha256"]:
        fail(f"{archive.name} has the digest {actual}, not the one in font.json")
    unpacked = build / "unpacked"
    unpack(archive, unpacked)

    bundle = build / f"{font['name']}.igvtfont"
    shutil.rmtree(bundle, ignore_errors=True)
    bundle.mkdir()
    for entry in font["fonts"]:
        source = unpacked / entry
        if not source.is_file():
            fail(f"{archive.name} has no {entry}")
        shutil.copyfile(source, bundle / source.name)

    # A project that leaves its license out of the archive has it committed beside font.json.
    places = (unpacked / font["licenseFile"], repository / font["licenseFile"])
    license_file = next((path for path in places if path.is_file()), None)
    if license_file is None or not license_file.read_text(encoding="utf-8").strip():
        fail(f"there is no license at {font['licenseFile']}")
    shutil.copyfile(license_file, bundle / LICENSE)

    with (bundle / MANIFEST).open("wb") as file:
        plistlib.dump({
            "FormatVersion": FORMAT_VERSION,
            "Identifier": font["name"],
            "Family": font["family"],
            "Version": font["version"],
            "Files": [Path(entry).name for entry in font["fonts"]],
            "License": font["license"],
            "Homepage": font["homepage"],
        }, file, sort_keys=False)
    for path in [bundle, *bundle.iterdir()]:
        path.chmod(0o755 if path.is_dir() else 0o644)
    verify_bundle(bundle)
    return bundle


def verify_bundle(bundle):
    """Hold the finished bundle to FORMAT.md, from its manifest and its font files alone."""
    manifest = plistlib.loads((bundle / MANIFEST).read_bytes())
    for key, kind in REQUIRED.items():
        if type(manifest.get(key)) is not kind or not manifest[key]:
            fail(f"{MANIFEST}: {key} is missing or is not of the type {kind.__name__}")
    if manifest["FormatVersion"] != FORMAT_VERSION:
        fail(f"{MANIFEST}: FormatVersion is {manifest['FormatVersion']}, not {FORMAT_VERSION}")
    if manifest["Identifier"] + ".igvtfont" != bundle.name:
        fail(f"{MANIFEST}: the identifier {manifest['Identifier']} is not the name of {bundle.name}")

    listed = manifest["Files"]
    if any(not isinstance(name, str) or "/" in name or ".." in name for name in listed):
        fail(f"{MANIFEST}: Files may only hold names of files in the bundle: {listed}")
    present = sorted(path.name for path in bundle.iterdir())
    if sorted([*listed, MANIFEST, LICENSE]) != present:
        fail(f"{MANIFEST} lists {sorted(listed)}, but {bundle.name} holds {present}")
    for name in listed:
        if Path(name).suffix.lower() not in FONT_SUFFIXES:
            fail(f"{MANIFEST}: {name} is not a font file")
        for family, style, spacing in faces(bundle / name):
            if family != manifest["Family"]:
                fail(f"{name} is of the family {family!r}, not {manifest['Family']!r}")
            if spacing not in MONOSPACED:
                fail(f"{name} ({style}) is proportional; a terminal needs a monospaced font")
            print(f"{name}: {family}, {style}, {MONOSPACED[spacing]}")


def package(font, bundle, architecture, packages):
    folder = f"{LAYOUTS[architecture]}/usr/share/ighostvt/fonts/{bundle.name}"
    output = packages / f"{package_id(font['name'])}_{font['packageVersion']}_{architecture}.deb"
    with tempfile.TemporaryDirectory() as temporary:
        staging = Path(temporary) / "root"
        shutil.copytree(bundle, staging / folder.lstrip("/"))
        control = staging / "DEBIAN" / "control"
        control.parent.mkdir()
        control.write_text(CONTROL.format_map(font | {
            "package": package_id(font["name"]),
            "architecture": architecture,
            "description": "\n".join(f" {line}" for line in font["description"]),
            "installed_size": sum(-(-path.stat().st_size // 1024) for path in bundle.iterdir()),
        }), encoding="utf-8")
        for path in [staging, *staging.rglob("*")]:
            path.chmod(0o755 if path.is_dir() else 0o644)
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "-Zxz", "-z9", "-b", str(staging), str(output)],
            check=True, stdout=subprocess.DEVNULL,
        )
    verify_package(bundle, architecture, folder, output)
    return output


def members(deb, part):
    """Every entry of one of the package's two archives, with the digest of each file."""
    with subprocess.Popen(["dpkg-deb", part, str(deb)], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
            for member in archive:
                content = archive.extractfile(member) if member.isfile() else None
                digest = hashlib.file_digest(content, "sha256").hexdigest() if content else None
                yield member, "/" + member.name.removeprefix(".").strip("/"), digest
        process.stdout.read()
    if process.returncode:
        fail(f"dpkg-deb cannot read {deb.name}")


def verify_package(bundle, architecture, folder, deb):
    """Read the finished package back: what is in it is what the person installs."""
    control = {path for _, path, _ in members(deb, "--ctrl-tarfile")}
    if control != {"/", "/control"}:
        fail(f"{deb.name} holds more than a control file: {sorted(control)}")
    field = subprocess.run(["dpkg-deb", "-f", str(deb), "Architecture"], capture_output=True, text=True, check=True)
    if field.stdout.strip() != architecture:
        fail(f"{deb.name} says it is for {field.stdout.strip()}")

    expected = {f"{folder}/{path.name}": sha256(path) for path in bundle.iterdir()}
    installed = {}
    for member, path, digest in members(deb, "--fsys-tarfile"):
        if member.uid or member.gid:
            fail(f"{deb.name}: {path} does not belong to root")
        if member.mode & 0o777 != (0o755 if member.isdir() else 0o644):
            fail(f"{deb.name}: {path} has the mode {member.mode:o}")
        if member.isdir():
            if not f"{folder}/".startswith(path.rstrip("/") + "/"):
                fail(f"{deb.name}: {path} is outside {folder}")
        else:
            installed[path] = digest
    if installed != expected:
        fail(f"{deb.name} installs {sorted(installed)}, not {sorted(expected)}")


def zip_bundle(bundle):
    """The bundle as one file, to hand to someone without a package manager."""
    output = bundle.with_name(bundle.name + ".zip")
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(bundle.iterdir()):
            archive.write(path, f"{bundle.name}/{path.name}")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", action="store_true", help="also make build/<name>.igvtfont.zip, which no release includes")
    options = parser.parse_args()

    repository = Path.cwd()
    font = load(repository)
    check_configuration(font)
    if not (repository / "docs/icon.png").is_file():
        fail("docs/icon.png is missing; the package points at it")
    build = repository / "build"
    build.mkdir(exist_ok=True)
    bundle = make_bundle(font, repository, build)

    packages = build / "packages"
    shutil.rmtree(packages, ignore_errors=True)
    packages.mkdir()
    built = [package(font, bundle, architecture, packages) for architecture in LAYOUTS]
    (packages / "SHA256SUMS").write_text("".join(f"{sha256(deb)}  {deb.name}\n" for deb in built))
    (packages / "release-notes.md").write_text(
        NOTES.format_map(font | {"package": package_id(font["name"])}), encoding="utf-8")
    if options.zip:
        built.append(zip_bundle(bundle))
    for file in built:
        print(f"{file.relative_to(repository)}: {file.stat().st_size / 1_000_000:.1f} MB")


if __name__ == "__main__":
    main()
