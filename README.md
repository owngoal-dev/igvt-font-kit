# igvt-font-kit

Makes and builds font packages for [iGhostVT](https://github.com/owngoal-dev/iGhostVT), one repository per font. [`SKILL.md`](SKILL.md) is the guide, for people and for coding agents.

| Path | What it is |
| --- | --- |
| [`FORMAT.md`](FORMAT.md) | The `.igvtfont` bundle that a package installs |
| `scripts/new-font.py` | Makes a font repository from the archive its project publishes |
| `scripts/render-icon.sh` | Draws the icon: "Aa" in the font, with the iGhostVT ghost |
| `scripts/build.py` | Builds and checks the bundle and its rootless and roothide packages |
| `.github/workflows/font.yml` | The release workflow every font repository calls |
| `template/` | What a new font repository starts from |

Fonts packaged with it:

- [Maple Mono CN](https://github.com/owngoal-dev/igvt-font-maple-mono-cn)

## License

[MIT](LICENSE). A packaged font keeps its own license.
