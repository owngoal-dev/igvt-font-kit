---
name: igvt-font-kit
description: Package a monospaced font for the iGhostVT terminal on iOS as its own repository, igvt-font-<name>, with rootless and roothide debs, an icon, and a release workflow. Use when asked to add a font to iGhostVT, make an igvt-font package, update a packaged font to a new version, or redraw a font package's icon.
---

# igvt-font-kit

One font, one repository, one package. A font repository holds `font.json`, an icon, a page and a workflow of a few lines; the font files themselves are downloaded at build time and never committed. The build is here, in `scripts/build.py`.

Needs `dpkg-deb`, `fc-scan` (fontconfig) and ImageMagick 7: `brew install dpkg fontconfig imagemagick`.

## The contract with iGhostVT

- A package installs one bundle, `<name>.igvtfont`, into `/usr/share/ighostvt/fonts/`, under `/var/jb` on rootless and with no prefix on roothide. [`FORMAT.md`](FORMAT.md) describes the bundle. The build writes its manifest from `font.json`; never write one by hand.
- Without a package manager, a person downloads `<name>.igvtfont.zip`, extracts it in Files and opens the `.igvtfont`; iGhostVT installs it and can remove it again.
- iGhostVT shows Font in Settings only when it finds a font in either place.
- There are no maintainer scripts. iGhostVT looks again when it comes to the front.

## Add a font

1. **Check the license.** It must allow redistribution, as the SIL Open Font License does. If it does not, or there is none, stop and say so. Files are packaged unmodified: many licenses reserve the font's name for unmodified files.
2. **Pick the archive.** Use a release of a fixed version, never a "latest" URL.
   - Take static fonts over a variable one, and unhinted over hinted: iOS ignores hinting.
   - Skip the Nerd Font build when there is another. Ghostty has those symbols built in, and they only make the package larger.
   - Four files are enough: regular, bold, italic, bold italic.
3. **Make the repository.** `<name>` is the family in lower case with hyphens. The version is written as the font's project writes it; the package gets three numbers, so 7.9 becomes 7.9.0.

   ```sh
   python3 scripts/new-font.py https://github.com/subframe7536/maple-font/releases/download/v7.9/MapleMono-CN-unhinted.zip \
     --name maple-mono-cn --version 7.9 --license OFL-1.1 --minimum-app 1.7.7-479 \
     --homepage https://github.com/subframe7536/maple-font --author "The Maple Mono Project Authors" \
     --summary "A rounded monospaced font with Chinese characters exactly two columns wide"
   ```

   `--minimum-app` is the first iGhostVT release that loads fonts; take it from another font repository's `font.json`.
4. **Read what it made.** Compare the digest in `font.json` with the one the project publishes. Look at `docs/icon.png`: the letters are centred and clear of the ghost. Improve `description` in `font.json` if the font has something to say; its lines are at most 76 characters.
5. **Build it**, from the font repository: `python3 ../igvt-font-kit/scripts/build.py`. It refuses a proportional font, a second family, a missing license, and a bundle or package that holds anything `font.json` does not list. The packages and the zip of the bundle land in `build/packages`.
6. **Try it** on a rootless and a roothide device: Font appears in Settings, the four styles and any Chinese line up, and removing the package brings the default font back. Then open the `.igvtfont` from the zip in Files, and remove that font in iGhostVT.

## Publish

Order matters; each step depends on the one before.

1. Create `owngoal-dev/igvt-font-<name>`, public, and push `main`. Turn on GitHub Pages for `main` and `/docs`: the package's icon is served from there.
2. Run the Release workflow by hand. Without a tag it only builds.
3. Push the tag `v<packageVersion>`. The workflow refuses it when the iGhostVT in `minimumApp` is not released.
4. Only then add the repository to `manifest.json` in [owngoal-packages](https://github.com/owngoal-dev/owngoal-packages), with both architectures. Its build fails on a repository that has no release.
5. Add the font to the list in this kit's `README.md`.

## Update a font

Change `version`, `packageVersion`, `source.url` and `source.sha256` in `font.json`, build, then push the new tag. To package the same font again, add a number to `packageVersion`: `7.9.0-1`.
