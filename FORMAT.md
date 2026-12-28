# The `.igvtfont` bundle

One font family for iGhostVT, as a directory:

```text
maple-mono-cn.igvtfont/
  manifest.plist
  MapleMono-CN-Regular.ttf
  MapleMono-CN-Bold.ttf
  MapleMono-CN-Italic.ttf
  MapleMono-CN-BoldItalic.ttf
  LICENSE.txt
```

iGhostVT reads the bundles in `/usr/share/ighostvt/fonts/` of the bootstrap it is installed in. That is `/var/jb/usr/share/ighostvt/fonts/` on rootless.

## `manifest.plist`

A property list with a dictionary at its root.

| Key | Type | Required | Value |
| --- | --- | --- | --- |
| `FormatVersion` | Integer | Yes | `1` |
| `Identifier` | String | Yes | The bundle's name without `.igvtfont`, such as `maple-mono-cn` |
| `Family` | String | Yes | The family name, exactly as every font file has it. It becomes Ghostty's `font-family` |
| `Version` | String | Yes | The font's version as its project writes it, such as `7.9` |
| `Files` | Array of strings | Yes | The font files to load. Names of files directly in the bundle, with no `/` and no `..` |
| `License` | String | No | An SPDX identifier, such as `OFL-1.1` |
| `Homepage` | String | No | The font project's page |

`Files` lists every font file in the bundle and nothing else: `manifest.plist` and `LICENSE.txt` are not in it. All of them are monospaced; Chinese, Japanese and Korean characters may be two columns wide.

A change that an older iGhostVT could not read raises `FormatVersion`.
