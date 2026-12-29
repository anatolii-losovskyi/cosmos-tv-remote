#!/bin/bash
# Runs everything against a fake adb, in a temporary home folder.
set -u
root=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export HOME=$T XDG_CONFIG_HOME=$T/.config XDG_DATA_HOME=$T/.local/share XDG_STATE_HOME=$T/.local/state XDG_RUNTIME_DIR=$T/run ADB_LOG=$T/adb.log
unset DISPLAY WAYLAND_DISPLAY; mkdir -p "$T/fake" "$T/run"; fail=0
cat > "$T/fake/adb" <<'EOS'
#!/bin/bash
echo "$*" >> "$ADB_LOG"
[ "$3" != push ] || cp "$4" "$(dirname "$ADB_LOG")/pushed"
case "$*" in *"echo ready"*) echo ready;; *"pm path"*) echo package:/x;; *"packages -3"*) printf "MemAvailable: 409600 kB\npackage:org.videolan.vlc\npackage:com.spotify.tv.android\npackage:com.disney.disneyplus\n---\norg.videolan.vlc\ncom.spotify.tv.android\ncom.disney.disneyplus\n";; *force-stop*) echo "MemAvailable: 512000 kB";; esac
EOS
printf '#!/bin/sh\n' > "$T/fake/notify-send"; chmod +x "$T/fake/"*; export PATH=$T/fake:$PATH
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
"$root/install.sh" 127.0.0.1 "My TV's name" >/dev/null; check install '[ $? = 0 ]'
head -c 100000 /dev/urandom > "$T/It's a [test] & film #1.mkv"; echo secret > "$T/private.mkv"; echo sub > "$T/It's a [test] & film #1.srt"
"$HOME/.local/bin/tvplay" "$T/It's a [test] & film #1.mkv" >/dev/null; check play '[ $? = 0 ]'
url=$(grep -oP -- '-d \K\S+' "$ADB_LOG" | tail -1)
base=${url%/*}
check "full download" 'curl -s --noproxy "*" "$url" | cmp -s - "$T/It'"'"'s a [test] & film #1.mkv"'
check "other apps closed first, not VLC" 'grep "force-stop com.disney.disneyplus" "$ADB_LOG" | grep -q "force-stop com.spotify" && ! grep -qE "force-stop org|kill-all" "$ADB_LOG"'
check "seeking (HTTP range)" '[ "$(curl -s --noproxy "*" -r 5000-5099 "$url" | wc -c)" = 100 ]'
check "subtitles sent to the TV" 'grep "push .* /data/local/tmp/cosmos-tv-remote-sub.srt" "$ADB_LOG" >/dev/null && grep "am start" "$ADB_LOG" | grep -q -- "--es subtitles_location /data/local/tmp/cosmos-tv-remote-sub.srt"'
subs() { : > "$ADB_LOG"; "$HOME/.local/bin/tvplay" "$1" > "$T/out"; sed -n 's/^Subtitles: //p' "$T/out"; }
mkdir -p "$T/m1" "$T/m2/Subs" "$T/m3/Subs/Show S01E02"; touch "$T/m1/Film.x265-X.mp4" "$T/m1/Film.x265-X.eng.srt" "$T/m1/Film.x265-X.eng.forced.srt" "$T/m1/Film.x265-X.ukr.srt" "$T/m1/Other.srt" \
    "$T/m2/Film.mp4" "$T/m2/Subs/2_English.srt" "$T/m2/Subs/3_French.srt" "$T/m3/Show S01E01.mkv" "$T/m3/Show S01E02.mkv" "$T/m3/Subs/Show S01E02/2_English.srt" "$T/m3/Subs/stray.srt"
check "subtitles by language" '[ "$(subs "$T/m1/Film.x265-X.mp4")" = Film.x265-X.eng.srt ]'
echo SUBTITLES=uk,en >> "$T/.config/cosmos-tv-remote/config"; touch "$T/m1/Two.mp4" "$T/m1/Two.srt" "$T/m1/Two.2.mp4" "$T/m1/Two.2.srt" "$T/m1/Cut.mp4" "$T/m1/Cut.Enhanced.fr.srt" "$T/m1/Cut.en.hi.srt" "$T/m1/Cut.en.srt"
printf '\xcf\xf0\xe8\xe2\xb3\xf2\n' > "$T/m1/Old.ukr.srt"; touch "$T/m1/Old.mp4"
check "subtitles of another part are left alone" '[ "$(subs "$T/m1/Two.mp4")" = Two.srt ] && [ "$(subs "$T/m1/Two.2.mp4")" = Two.2.srt ]'
check "language is a whole word" '[ "$(subs "$T/m1/Cut.mp4")" = Cut.en.srt ]'
subs "$T/m1/Old.mp4" >/dev/null; check "old encodings become UTF-8" '[ "$(cat "$T/pushed")" = "$(printf "\320\237\321\200\320\270\320\262\321\226\321\202")" ]'
check "preferred language" '[ "$(subs "$T/m1/Film.x265-X.mp4")" = Film.x265-X.ukr.srt ]'
check "subtitles in a Subs folder" '[ "$(subs "$T/m2/Film.mp4")" = 2_English.srt ] && [ "$(subs "$T/m3/Show S01E02.mkv")" = 2_English.srt ] && [ -z "$(subs "$T/m3/Show S01E01.mkv")" ]'
"$HOME/.local/bin/tvplay" "$T/It's a [test] & film #1.mkv" >/dev/null
check "other files hidden" '! curl -sf --noproxy "*" "${base:?}/private.mkv"'
check "path token needed" '! curl -sf --noproxy "*" http://127.0.0.1:8090/ >/dev/null'
"$HOME/.local/bin/tvplay" "$T/private.mkv" >/dev/null; check "second file replaces first" '! curl -sf --noproxy "*" "$url" >/dev/null'
url2=$(grep -oP -- '-d \K\S+' "$ADB_LOG" | tail -1); check "address stays stable" '[ "${url2%/*}" = "$base" ]'
cp "$T/fake/adb" "$T/adb.bak"; sed -i 's/\*force-stop\*) echo/*force-stop*) sleep 2; echo/' "$T/fake/adb"; : > "$ADB_LOG"
"$HOME/.local/bin/tvplay" "$T/It's a [test] & film #1.mkv" >/dev/null & sleep 1; "$HOME/.local/bin/tvplay" "$T/private.mkv" >/dev/null; wait
check "a replaced video sends no subtitles" "! grep -q push \"$ADB_LOG\""
check "of two quick choices only the last one starts" '[ "$(grep -c "am start" "$ADB_LOG")" = 1 ] && grep "am start" "$ADB_LOG" | grep -q private'
cp "$T/adb.bak" "$T/fake/adb"
"$HOME/.local/bin/tvplay" --stop; check stop '! curl -s --noproxy "*" "http://127.0.0.1:8090/" >/dev/null'
mkdir -p "$HOME/.local/state/cosmos-tv-remote"; echo "{\"$T/private.mkv\": 600}" > "$HOME/.local/state/cosmos-tv-remote/positions.json"
"$HOME/.local/bin/tvplay" "$T/private.mkv" >/dev/null; check "continues where it was left" 'grep -q -- "--el position 595000 -p" "$ADB_LOG"'; "$HOME/.local/bin/tvplay" --stop
"$HOME/.local/bin/tvplay" /nope 2>/dev/null; check "missing file fails" '[ $? != 0 ]'
export XDG_RUNTIME_DIR=$T/run
sed -i "s/^AUTO_NEXT=.*/AUTO_NEXT=no # mine/; s/^KEEP_APPS=.*/KEEP_APPS='a.b, c.d'/" "$T/.config/cosmos-tv-remote/config"
"$root/install.sh" 127.0.0.2 >/dev/null
check "reinstall keeps edited settings" '( . "$T/.config/cosmos-tv-remote/config"; [ "$AUTO_NEXT" = no ] && [ "$KEEP_APPS" = "a.b, c.d" ] )'
check "reinstall keeps name, updates address" '( . "$T/.config/cosmos-tv-remote/config"; [ "$TV_NAME" = "My TV'"'"'s name" ] && [ "$TV_HOST" = 127.0.0.2 ] )'
bash -c 'exec -a tvremote sleep 60' & old=$!; echo $old > "$XDG_RUNTIME_DIR/.tvremote.lock"; sleep 0.3
"$root/install.sh" >/dev/null; up=$?; sleep 0.3; check "update closes the old window" "! kill -0 $old 2>/dev/null"; (exit $up); check "update without an address" '[ $? = 0 ] && grep -q "^TV_HOST=127.0.0.2$" "$T/.config/cosmos-tv-remote/config"'
"$root/install.sh" --uninstall >/dev/null; check "uninstall removes our files" '[ ! -e "$HOME/.local/bin/tvplay" ]'
printf '#!/bin/sh\ntouch "%s/ran"\n' "$T" > "$HOME/.local/bin/tvplay"; chmod +x "$HOME/.local/bin/tvplay"
"$root/install.sh" --uninstall >/dev/null; check "uninstall leaves other files alone" '[ -e "$HOME/.local/bin/tvplay" ] && [ ! -e "$T/ran" ]'
"$root/install.sh" 127.0.0.1 >/dev/null; "$root/install.sh" --uninstall >/dev/null
check "uninstall restores the old file" 'grep -q "$T/ran" "$HOME/.local/bin/tvplay" && [ ! -e "$T/ran" ]'
exit $fail
