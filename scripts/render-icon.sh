#!/usr/bin/env bash
#
# Draw a font's icon: "Aa" in the font, centred, with the iGhostVT ghost at the top left.
# Needs ImageMagick 7.

set -Eeuo pipefail

if [[ "$#" -ne 2 ]]; then
    echo "usage: $0 <regular-font-file> <output-directory>" >&2
    exit 64
fi

font="$1"
output="$2"
ghost="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../assets" && pwd -P)/ghost.png"
mkdir -p "$output"

# A square without rounded corners: the package manager cuts them.
draw() {
    local file="$1" top="$2" bottom="$3" ink="$4"
    magick -size 1024x1024 "gradient:$top-$bottom" \
        \( -background none -fill "$ink" -font "$font" -pointsize 560 label:Aa -trim +repage -resize '640x480>' \) \
        -gravity center -composite \
        \( "$ghost" -resize x180 \) -gravity northwest -geometry +90+80 -composite \
        -strip -alpha off "PNG24:$output/$file"
}

draw icon.png '#ffffff' '#e4e7ee' '#23242b'
draw icon-dark.png '#3a3b44' '#17181d' '#ffffff'
