#!/bin/bash
# Usage: ./install.sh [TV_IP ["TV name"]]   |   ./install.sh --uninstall
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bin="$HOME/.local/bin"
conf="${XDG_CONFIG_HOME:-$HOME/.config}/cosmos-tv-remote"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
data="${XDG_DATA_HOME:-$HOME/.local/share}/cosmos-tv-remote"
menu="${XDG_DATA_HOME:-$HOME/.local/share}/nautilus/scripts"

close_remote() {   # an open window would keep running the old version
    local lock="${XDG_RUNTIME_DIR:-$HOME}/.tvremote.lock" pid
    [ -s "$lock" ] || return 0
    pid=$(cat "$lock")
    if [[ "$pid" =~ ^[0-9]+$ ]] && tr '\0' ' ' 2>/dev/null < "/proc/$pid/cmdline" | grep -q tvremote; then
        kill "$pid" 2>/dev/null && echo "Closed the open remote window."
    fi
    return 0
}
if [ "${1:-}" = "--uninstall" ]; then
    close_remote
    for f in "$bin/tvplay" "$bin/tvremote" "$bin/tvfind"; do   # touch only our own files
        if [ -f "$f" ] && grep -q cosmos-tv-remote "$f"; then
            [ "$f" != "$bin/tvplay" ] || "$f" --stop || true
            rm -f "$f"
            if [ -e "$f.bak" ]; then mv "$f.bak" "$f"; echo "Restored your old $f"; fi
        fi
    done
    rm -f "$apps/cosmos-tv-remote.desktop" "$menu/Play on TV"
    if [ -r "$conf/config" ] && command -v adb >/dev/null; then   # remove the helper from the TV, if it answers
        ( . "$conf/config"; timeout 5 adb -s "$TV_HOST:${TV_PORT:-5555}" shell rm -f /data/local/tmp/cosmos-tv-remote.jar "/data/local/tmp/cosmos-tv-remote-sub.*" ) >/dev/null 2>&1 </dev/null || true
    fi
    rm -rf "$conf" "$data" "${XDG_STATE_HOME:-$HOME/.local/state}/cosmos-tv-remote"
    echo "Removed."; exit 0
fi
ip="${1:-}"
[ -n "$ip" ] || ip=$(sed -n 's/^TV_HOST=//p' "$conf/config" 2>/dev/null | head -n 1) || true   # an update keeps the address
if [ -z "$ip" ]; then
    echo "Looking for TVs on this network..."
    found=$("$here/bin/tvfind") || exit 1
    echo "$found"
    [ "$(wc -l <<< "$found")" = 1 ] || { echo "Several devices found. Run: ./install.sh TV_IP"; exit 1; }
    ip=${found%%$'\t'*}
    foundname=$(cut -f2 <<< "$found")
fi
name="${2:-}"
[[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usage: ./install.sh TV_IP [\"TV name\"]"; exit 2; }
missing=()
for p in adb:adb rclone:rclone curl:curl ffprobe:ffmpeg notify-send:libnotify-bin; do command -v "${p%%:*}" >/dev/null || missing+=("${p#*:}"); done
/usr/bin/python3 -c 'import tkinter' 2>/dev/null || missing+=(python3-tk)
if [ ${#missing[@]} -gt 0 ]; then echo "Install these first: sudo apt install ${missing[*]}"; exit 1; fi

mkdir -p "$bin" "$conf" "$apps" "$data" "$menu"
for f in "$bin/tvplay" "$bin/tvremote" "$bin/tvfind"; do   # keep files that are not ours
    if [ -e "$f" ] && ! grep -q cosmos-tv-remote "$f"; then mv "$f" "$f.bak"; echo "Kept your old $f as $f.bak"; fi
done
close_remote
install -m 755 "$here/bin/tvplay" "$here/bin/tvremote" "$here/bin/tvfind" "$bin/"
/usr/bin/python3 - "$conf/config" "$name" "$ip" "${foundname:-}" <<'EOS'
import re, secrets, shlex, sys
path, name, ip, foundname = sys.argv[1:]
try: old = open(path).read()
except FileNotFoundError: old = ''
conf = {}
for line in old.splitlines():
    try: conf.update(w.split('=', 1) for w in shlex.split(line, comments=True) if '=' in w)
    except ValueError: pass
keep = lambda key, default: shlex.quote(conf.get(key, default)) if conf.get(key, default) else ''
if not name:   # keep the name from the last install, then the one the TV reported
    m = re.search(r'(?m)^TV_NAME=(.*)$', old)
    try: name = ''.join(shlex.split(m[1])[:1]) if m else ''
    except ValueError: pass
    name = name or foundname or 'Android TV'
with open(path, 'w') as f:
    f.write(f'TV_NAME={shlex.quote(name)}\nTV_HOST={ip}\nTV_PORT={keep("TV_PORT", "5555")}\n'
            f'HTTP_PORT={keep("HTTP_PORT", "8090")}\nTOKEN={keep("TOKEN", secrets.token_hex(8))}\nAUTO_NEXT={keep("AUTO_NEXT", "yes")}\nCLOSE_APPS_FIRST={keep("CLOSE_APPS_FIRST", "yes")}\nKEEP_APPS={keep("KEEP_APPS", "")}\nSUBTITLES={keep("SUBTITLES", "en")}\n')
    same = re.search(rf'(?m)^TV_HOST={re.escape(ip)}$', old)
    ident = re.search(r'(?m)^TV_ID=([\w-]+)$', old)
    if same and ident: f.write(f'TV_ID={ident[1]}\n')
    mac = re.search(r'(?m)^TV_MAC=([\w-]+)$', old)
    if same and mac: f.write(f'TV_MAC={mac[1]}\n')
EOS
chmod 600 "$conf/config"
"$bin/tvfind" --learn 2>/dev/null || true   # lets the scripts find the TV if its address changes
cat > "$menu/Play on TV" <<EOS
#!/bin/bash
exec "$bin/tvplay" "\$(head -n 1 <<< "\$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS")"
EOS
chmod +x "$menu/Play on TV"
install -m 644 "$here/docs/icon.svg" "$here"/assets/*.png "$here/assets/layout.json" "$here/tv/tvmedia.jar" "$data/"
cat > "$apps/cosmos-tv-remote.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=TV Remote
Comment=Control the TV from this computer
Exec="$bin/tvremote"
Icon=$data/icon.svg
Terminal=false
Categories=AudioVideo;
StartupWMClass=Tvremote
EOS
echo "Installed. Right-click a video in Files > Scripts > Play on TV, or open \"TV Remote\" from the app menu."
echo "First time? Turn the TV on, run: adb connect $ip:$(sed -n 's/^TV_PORT=//p' "$conf/config"), and allow this computer on the TV."
