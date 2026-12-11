#!/bin/sh
# Render every SVG here to a 2x PNG with headless Chrome. Usage: sh render.sh
CHROME="${CHROME:-/c/Program Files/Google/Chrome/Application/chrome.exe}"
cd "$(dirname "$0")"
for f in *.svg; do
  w=$(sed -n "s/.*width='\([0-9]*\)'.*height='\([0-9]*\)' viewBox.*/\1/p" "$f" | head -1)
  h=$(sed -n "s/.*width='\([0-9]*\)'.*height='\([0-9]*\)' viewBox.*/\2/p" "$f" | head -1)
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
    --window-size="$w,$h" --screenshot="$(pwd -W)/${f%.svg}.png" "file:///$(pwd -W)/$f" >/dev/null 2>&1
  echo "$f -> ${f%.svg}.png ($w x $h @2x)"
done
