#!/bin/bash
# Builds tvmedia.jar. Needs: sudo apt install default-jdk-headless dalvik-exchange libandroid-23-java
set -eu
cd "$(dirname "$0")"; out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
sdk=$(dpkg -L libandroid-23-java | grep 'android-23.*\.jar$\|android\.jar$' | head -n 1)
javac -nowarn -source 8 -target 8 -bootclasspath "$sdk" -d "$out" TvMedia.java
dalvik-exchange --dex --output="$out/classes.dex" "$out"
python3 - "$out/classes.dex" tvmedia.jar <<'EOS'
import sys, zipfile
# A fixed date keeps the file identical between builds
with zipfile.ZipFile(sys.argv[2], 'w') as z:
    z.writestr(zipfile.ZipInfo('classes.dex', (2026, 1, 1, 0, 0, 0)), open(sys.argv[1], 'rb').read())
EOS
sha256sum tvmedia.jar
