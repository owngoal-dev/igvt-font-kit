<img src="docs/icon.png" width="96" alt="">

# @TITLE@ for iGhostVT

@SUMMARY@. Packaged for [iGhostVT](https://github.com/owngoal-dev/iGhostVT) on iOS.

## Install

Add `https://apt.owngoal.dev/` to your package manager and install **@TITLE@**, or download a package from [Releases](https://github.com/owngoal-dev/igvt-font-@NAME@/releases):

| Your bootstrap | Package |
| --- | --- |
| rootless | `iphoneos-arm64` |
| roothide | `iphoneos-arm64e` |

Without a package manager, download `@NAME@.igvtfont.zip` from [Releases](https://github.com/owngoal-dev/igvt-font-@NAME@/releases), extract it in Files and open the `.igvtfont` file. iGhostVT installs it.

Then open Settings in iGhostVT and choose **@TITLE@** under **Font**. Removing the font returns the terminal to its default one.

## Build

`font.json` names the font's archive, its digest and the files to package. They are installed as one [`.igvtfont` bundle](https://github.com/owngoal-dev/igvt-font-kit/blob/main/FORMAT.md), the same in both packages. The packaging itself is in [igvt-font-kit](https://github.com/owngoal-dev/igvt-font-kit); with it beside this repository, and `dpkg` and `fontconfig` installed:

```sh
python3 ../igvt-font-kit/scripts/build.py
```

A tag `vX.Y.Z` that matches `packageVersion` in `font.json` builds and releases both packages and the bundle.

## License

@TITLE@ is made by @AUTHOR@ and comes from [the original project](@HOMEPAGE@) unmodified. Its license is in the package. The files in this repository are under the [MIT License](LICENSE).
