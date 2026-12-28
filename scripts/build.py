#!/usr/bin/env python3
"""Build the rootless and roothide packages of the font repository in the current directory.

Everything comes from its font.json. The packages, SHA256SUMS and release-notes.md land in build/packages.
"""

import hashlib
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from fontkit import FONT_SUFFIXES, MONOSPACED, download, faces, fail, load, package_id, sha256, unpack

# The architecture names the bootstrap's layout, not a CPU. Paths of a roothide
# package are relative to the root that the bootstrap picks, so they have no prefix.
LAYOUTS = {"iphoneos-arm64": "/var/jb", "iphoneos-arm64e": ""}

CONTROL = """\
Package: {package}
Name: {title}
Version: {version}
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
| rootless | `{package}_{version}_iphoneos-arm64.deb` |
| roothide | `{package}_{version}_iphoneos-arm64e.deb` |

Needs iGhostVT {minimumApp} or later. Choose the font in iGhostVT's Settings, under Font.

The fonts are the unmodified files of [the original project]({homepage}). Verify your download against `SHA256SUMS`.
"""


def check_configuration(font):
    patterns = {
        "name": r"[a-z0-9]+(-[a-z0-9]+)*",
        "version": r"\d+\.\d+\.\d+(-\d+)?",
        "minimumApp": r"\d+\.\d+\.\d+-\d+",
        "homepage": r"https://\S+",
        "title": r"[^\n]+",
        "summary": r"[^\n]+[^.\n]",
        "author": r"[^\n]+",
    }
    for key, pattern in patterns.items():
        if not re.fullmatch(pattern, font[key]):
            fail(f"font.json: {key} is {font[key]!r}, which does not match {pattern}")


def collect(font, repository, build):
    """The files to install, by the name each one gets."""
    archive = build / "download" / font["source"]["url"].rsplit("/", 1)[1]
    if not archive.exists() or sha256(archive) != font["source"]["sha256"]:
        archive = download(font["source"]["url"], build / "download")
    if (actual := sha256(archive)) != font["source"]["sha256"]:
        fail(f"{archive.name} has the digest {actual}, not the one in font.json")
    unpacked = build / "unpacked"
    unpack(archive, unpacked)

    files = {}
    for entry in font["fonts"]:
        path = unpacked / entry
        if path.suffix.lower() not in FONT_SUFFIXES or not path.is_file():
            fail(f"{entry} is not a font in {archive.name}")
        for family, style, spacing in faces(path):
            if family != font["family"]:
                fail(f"{entry} is of the family {family!r}, not {font['family']!r}")
            if spacing not in MONOSPACED:
                fail(f"{entry} ({style}) is proportional; a terminal needs a monospaced font")
            print(f"{path.name}: {family}, {style}, {MONOSPACED[spacing]}")
        files[path.name] = path

    # A project that leaves its license out of the archive has it committed beside font.json.
    license_file = next((p for p in (unpacked / font["license"], repository / font["license"]) if p.is_file()), None)
    if license_file is None or not license_file.read_text(encoding="utf-8").strip():
        fail(f"there is no license at {font['license']}")
    files["LICENSE.txt"] = license_file
    if len(files) != len(font["fonts"]) + 1:
        fail("two of the files have the same name")
    return files


def package(font, files, architecture, packages):
    prefix = LAYOUTS[architecture]
    folder = f"{prefix}/usr/share/ighostvt/fonts/{font['name']}"
    output = packages / f"{package_id(font['name'])}_{font['version']}_{architecture}.deb"
    with tempfile.TemporaryDirectory() as temporary:
        staging = Path(temporary) / "root"
        installed = staging / folder.lstrip("/")
        installed.mkdir(parents=True)
        for name, source in files.items():
            shutil.copyfile(source, installed / name)
        control = staging / "DEBIAN" / "control"
        control.parent.mkdir()
        control.write_text(CONTROL.format_map(font | {
            "package": package_id(font["name"]),
            "architecture": architecture,
            "description": "\n".join(f" {line}" for line in font["description"]),
            "installed_size": sum(-(-path.stat().st_size // 1024) for path in files.values()),
        }), encoding="utf-8")
        for path in [staging, *staging.rglob("*")]:
            path.chmod(0o755 if path.is_dir() else 0o644)
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "-Zxz", "-z9", "-b", str(staging), str(output)],
            check=True, stdout=subprocess.DEVNULL,
        )
    verify(font, files, architecture, folder, output)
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


def verify(font, files, architecture, folder, deb):
    """Read the finished package back: what is in it is what the person installs."""
    control = {path for _, path, _ in members(deb, "--ctrl-tarfile")}
    if control != {"/", "/control"}:
        fail(f"{deb.name} holds more than a control file: {sorted(control)}")
    field = subprocess.run(["dpkg-deb", "-f", str(deb), "Architecture"], capture_output=True, text=True, check=True)
    if field.stdout.strip() != architecture:
        fail(f"{deb.name} says it is for {field.stdout.strip()}")

    expected = {f"{folder}/{name}": sha256(source) for name, source in files.items()}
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


def main():
    repository = Path.cwd()
    font = load(repository)
    check_configuration(font)
    if not (repository / "docs/icon.png").is_file():
        fail("docs/icon.png is missing; the package points at it")
    build = repository / "build"
    files = collect(font, repository, build)

    packages = build / "packages"
    shutil.rmtree(packages, ignore_errors=True)
    packages.mkdir(parents=True)
    built = [package(font, files, architecture, packages) for architecture in LAYOUTS]
    (packages / "SHA256SUMS").write_text("".join(f"{sha256(deb)}  {deb.name}\n" for deb in built))
    (packages / "release-notes.md").write_text(
        NOTES.format_map(font | {"package": package_id(font["name"])}), encoding="utf-8")
    for deb in built:
        print(f"{deb.relative_to(repository)}: {deb.stat().st_size / 1_000_000:.1f} MB")


main()
