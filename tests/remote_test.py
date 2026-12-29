#!/usr/bin/env python3
"""Tests the remote window against a fake adb. Needs a display: xvfb-run tests/remote_test.py"""
import os, subprocess, sys, tempfile, time
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = tempfile.mkdtemp(); run = T + '/cosmos-tv-remote'
os.makedirs(run); os.makedirs(T + '/bin')
open(run + '/config', 'w').write("TV_NAME='My TV'\nTV_HOST=1.2.3.4\nTV_PORT=5555\n")
open(T + '/bin/adb', 'w').write(r'''#!/bin/bash
cd "$(dirname "$0")/.."
echo "$*" >> log
case "$*" in
  *push*) touch pushed;;
  *'echo ready'*) echo ready;;
  *'pm list packages -3'*) printf 'MemAvailable:  409600 kB\npackage:com.spotify.tv.android\npackage:org.videolan.vlc\npackage:com.disney.disneyplus\n---\norg.videolan.vlc\ncom.spotify.tv.android\ncom.google.android.youtube.tv\nsystem_server\n';;
  *kill-all*) echo 'MemAvailable:  614400 kB';;
  *sha256sum*) [ -e pushed ] && sha256sum "$JAR";;
  *'dumpsys power'*) [ -e off ] && { echo 'error: device not found' >&2; exit 1; }; echo "  mWakefulness=$(cat power)";;
  *dumpsys*) echo "1000.00 5.0"; cat sessions 2>/dev/null;;
  *"TvMedia info"*) cat info;;
  *"TvMedia seek"*) [ -e noseek ] && { echo "Error: no"; exit 1; }; echo ok;;
  *"keyevent 164"*) sleep 12;;
  *"keyevent 85"*) [ -e up ] || { touch up; echo "error: device not found" >&2; exit 1; };;
esac
exit 0
''')
os.chmod(T + '/bin/adb', 0o755)
os.environ.update(XDG_CONFIG_HOME=T, XDG_STATE_HOME=T + '/state', XDG_RUNTIME_DIR=T, PATH=T + '/bin:' + os.environ['PATH'], JAR=root_dir + '/tv/tvmedia.jar')
def write(name, text): open(T + '/' + name, 'w').write(text)
def log(): return open(T + '/log').read()
def player(app, state, pos, title, actions=381):
    return (f'    x\n      package={app}\n      active=true\n      state=PlaybackState {{state={state}, position={pos}, buffered position=0, '
            f'speed={1.0 if state == 3 else 0.0}, updated=990000, actions={actions}, custom actions=[]}}\n      metadata: size=5, description={title}, null\n')
path = root_dir + '/bin/tvremote'
g = {'__name__': 'tvremote', '__file__': path}
exec(compile(open(path).read().replace('poll(); root.mainloop()', 'poll()'), path, 'exec'), g)
root = g['root']
def wait(seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until(): root.update(); time.sleep(0.02)
class Ev: pass
def ev(x, y): e = Ev(); e.x, e.y = x * g['Z'], y * g['Z']; return e
fails = 0
def check(name, ok):
    global fails; print('ok  ' if ok else 'FAIL', name); fails += not ok
film = lambda: g['film']

wait(1.5); check('no bar when nothing plays', not g['shown'])
YT, SP = 'com.google.android.youtube.tv', 'com.spotify.tv.android'
write('info', '1200000\tIron-air batteries: can rust solve it?\tDW News\n')
write('sessions', player(YT, 3, 538942, 'Iron-air, DW') + player(SP, 2, 5, 'Song')); g['refresh'].set()
wait(5, lambda: g['shown']); check('bar for YouTube', g['shown'] and film().app == YT and film().length == 1200)
check('position counts from the report', abs(film().position() - 549) < 4); check('helper copied once', log().count('push') == 1)
root.update(); subprocess.run(['import', '-window', 'root', os.environ.get('SHOT', T + '/shot.png')], stderr=subprocess.DEVNULL) if os.environ.get('SHOT') else None
g['click'](ev(100, g['Y'])); g['pull'](ev(170, g['Y'])); g['drop'](ev(0, 0)); wait(2)
check('jump goes to the exact place', f'TvMedia seek {YT} 600000' in log()); check('knob stays there', abs(film().position() - 600) < 4)
write('noseek', ''); g['hold'] = 0; g['click'](ev(100, g['Y'])); g['pull'](ev(24, g['Y'])); g['drop'](ev(0, 0)); wait(2)
check('a refused jump says so', 'cannot jump' in g['status'].get())
g['click'](ev(100, g['Y'])); write('sessions', ''); g['hold'] = 0; g['refresh'].set(); wait(3, lambda: not g['shown'])
check('video ends while dragging', not g['shown'] and g['drag'] is None)
write('sessions', player(SP, 2, 5000, 'Song') + '  mCurrentFocus=Window{1 u0 com.google.android.tvlauncher/.Main}\n'); g['refresh'].set(); wait(2)
check('paused app in the background is ignored', not g['shown'])
write('info', '0\tLive\t\n'); write('sessions', player(YT, 3, 100, 'Live')); g['refresh'].set(); wait(3); check('no bar for live video', not g['shown'])
write('sessions', ''); g['send']('Play', 85); wait(2); check('reconnects and retries after a drop', log().count('keyevent 85') == 2 and g['status'].get() == 'Play')
g['send']('Mute', 164); wait(13); check('no second press after a timeout', log().count('keyevent 164') == 1)
buttons = g['layout']['buttons']; gap = lambda y: y - (g['GAP'] if y >= g['LOW'] else 0)
check('every button reacts', all(g['at']((x + w / 2) * g['Z'], (gap(y) + h / 2) * g['Z']) == k for k, (x, y, w, h) in buttons.items()))
g['skip'](1); wait(1); check('next track in other apps', 'keyevent 87' in log())
folder = T + '/films'; os.makedirs(folder)
for n in ('harry.potter.s01e01.web-x.mkv', 'Harry.Potter.S01E02.HEVC[y].mkv', 'Harry Potter S01E04.mkv', 'Other.S01E03.mkv', 'Film 2026.mkv'): open(f'{folder}/{n}', 'w').close()
ep = lambda n, step=1: (g['episode'](f'{folder}/{n}', step) or '').rsplit('/', 1)[-1]
check('next episode found across naming styles', ep('harry.potter.s01e01.web-x.mkv') == 'Harry.Potter.S01E02.HEVC[y].mkv')
check('previous episode', ep('Harry.Potter.S01E02.HEVC[y].mkv', -1) == 'harry.potter.s01e01.web-x.mkv')
check('a missing episode is not skipped', ep('Harry.Potter.S01E02.HEVC[y].mkv') == '' and ep('Film 2026.mkv') == '')
played = []; g['play'] = lambda f: played.append(f) or ''
first = f'{folder}/harry.potter.s01e01.web-x.mkv'; now = {'url': 'http://x/y', 'server': 1, 'length': 100, 'file': first, 'time': 0}
g['shared'] = lambda: now
VLC = g['VLC']; write('info', '100000\tS01E01\t\n'); write('sessions', player(VLC, 3, 60000, 'S01E01')); g['refresh'].set(); wait(3)
import json; saved = lambda: json.load(open(g['positions']))
check('position is saved', 68 <= saved().get(first, 0) <= 80)
write('sessions', ''); g['refresh'].set(); wait(2); check('closing early does not start the next one', not played)
write('sessions', player(VLC, 3, 85000, 'S01E01')); g['refresh'].set(); wait(3); write('sessions', ''); g['refresh'].set(); wait(2)
check('next episode starts at the end', played == [f'{folder}/Harry.Potter.S01E02.HEVC[y].mkv']); check('finished video is forgotten', first not in saved())
write('sessions', player(VLC, 3, 50000, 'S01E01')); g['refresh'].set(); wait(3)
g['clean'](); wait(0.5); check('closing apps asks first during a video', 'kill-all' not in log())
g['clean'](); wait(6, lambda: 'Free memory' in g['status'].get()); last = [l for l in log().splitlines() if 'kill-all' in l][-1]
check('only running user apps are closed', 'stop org.videolan.vlc;' in last and 'stop com.google.android.youtube.tv;' in last and 'stop com.spotify.tv.android;' in last and last.count('force-stop') == 3)
check('free memory is shown', g['status'].get() == 'Closed 3 apps. Free memory: 400 → 600 MB'); check('nothing starts after closing', len(played) == 1)
g['restart'](); wait(0.5); one = log().count(' reboot'); g['restart'](); wait(8, lambda: ' reboot' in log()); wait(0.5)
lines = log().splitlines(); where = lambda t: max(i for i, l in enumerate(lines) if t in l)
check('restart closes apps first', where('force-stop') < where(' reboot') and log().count('kill-all') == 2)
check('restart needs two clicks', one == 0 and log().count(' reboot') == 1 and 'restarting' in g['status'].get())
write('power', 'Awake'); g['power'](); wait(1.5); check('power turns the TV off', log().count('keyevent 223') == 1 and g['status'].get() == 'The TV is off')
write('power', 'Asleep'); g['power'](); wait(1.5); check('power turns the TV on', log().count('keyevent 224') == 1 and g['status'].get() == 'The TV is on')
sent = []; g['wake_packet'] = lambda: (sent.append(1), len(sent) > 1 and os.path.exists(T + '/off') and os.remove(T + '/off'))
write('off', ''); g['power'](); wait(9, lambda: log().count('keyevent 224') == 2); wait(0.5); check('a sleeping TV is woken over the network', len(sent) == 2 and log().count('keyevent 224') == 2)
os.remove(g['positions']); played.clear()
write('sessions', player(VLC, 3, 60000, 'S01E01')); g['refresh'].set(); wait(3); f = film()
f.clock = (90, 1, time.monotonic() - 1200); write('sessions', ''); g['refresh'].set(); wait(2)
check('no next episode after the TV was off for long', not played)
write('sessions', player(VLC, 3, 85000, 'S01E01 again')); g['refresh'].set(); wait(3)
now['file'] = f'{folder}/Harry.Potter.S01E02.HEVC[y].mkv'; g['refresh'].set(); wait(2)
check('the old video keeps its own file', film().file == first)
import threading; bad = []
def many(n):
    try: [g['remember'](f'{n}-{i}', 100, 1000) for i in range(150)]
    except Exception as e: bad.append(e)
ts = [threading.Thread(target=many, args=(n,)) for n in range(3)]; [x.start() for x in ts]; [x.join() for x in ts]
check('positions survive several writers', not bad)
open(f'{folder}/._Harry.Potter.S01E03.mkv', 'w').close(); check('hidden files are ignored', ep('Harry.Potter.S01E02.HEVC[y].mkv') == '')
for n in ('Show 1x09 1920x1080.mkv', 'Show 1x10.mkv'): open(f'{folder}/{n}', 'w').close()
check('names like 1x02', ep('Show 1x09 1920x1080.mkv') == 'Show 1x10.mkv')
raised = []; root.lift = lambda: raised.append(1)
subprocess.run([sys.executable, path], timeout=10); wait(0.5); check('a second start shows the open window', raised == [1])
asked = []; gone = []; g['messagebox'].askyesnocancel = lambda *a, **k: asked.append(1)
root.destroy = lambda: gone.append(1)
g['film'] = f; f.app = VLC; g['close'](); check('closing during a video asks, Cancel keeps the window', asked and not gone)
g['film'] = None; g['close'](); check('closing without a video does not ask', len(asked) == 1 and gone)
g['film'] = None; g['starting'] = True; n = log().count('keyevent 87'); g['skip'](1); wait(0.5)
check('Next is ignored while a video starts', log().count('keyevent 87') == n); g['close'](); check('the window stays while a video starts', len(gone) == 1); g['starting'] = False
now['time'] = time.time(); g['close'](); check('closing right after Play asks', len(asked) == 2 and len(gone) == 1); now['time'] = 0
now['file'] = first; write('sessions', player(VLC, 3, 80000, 'Same')); g['refresh'].set(); wait(3); one = g['film']
now['file'] = f'{folder}/Harry.Potter.S01E02.HEVC[y].mkv'; write('sessions', player(VLC, 3, 1000, 'Same')); g['refresh'].set(); wait(3)
check('two episodes with one title are told apart', one.file == first and g['film'].file == now['file'])
texts = lambda: [g['view'].coords(i)[0] for i in g['view'].find_withtag('bar') if g['view'].type(i) == 'text' and g['view'].itemcget(i, 'text') == g['title_shown'][0]]
g['view'].delete('bar'); g['draw_title']('Short'); check('a short title stands still', len(texts()) == 1)
g['view'].delete('bar'); long = 'The Further Adventures of a Very Long File Name 2026 1080p WEB-DL HEVC x265 5.1'; g['draw_title'](long); a = texts()
items = g['view'].find_withtag('bar'); check('the title is covered at both sides', [g['view'].type(i) for i in items[-2:]] == ['image'] * 2)
g['title_shown'] = (long, time.monotonic() - 4); g['view'].delete('bar'); g['draw_title'](long); b = texts()
check('a long title runs', len(a) == 2 and a[0] - b[0] > 50 * g['Z'])
F = g['Film']; new = lambda at, ago=0, speed=1: (lambda x: (setattr(x, 'length', 1000), setattr(x, 'clock', (at, speed, time.monotonic() - ago)), x)[2])(F(VLC, 'k'))
check('the position stops without reports', abs(new(200, 600).position() - 230) < 1)
check('leaving during the credits is not the end', not new(965, 25).ended() and not new(990, 5, 0).ended())
check('a slow answer at the end is still the end', new(988, 35).ended())
g['film'] = new(400); g['film'].file = now['file']; g['stop'](); check('Stop saves the position', saved().get(now['file']) == 400)
g['film'] = new(400); g['film'].title = 'Short'; g['draw_bar'](); before = g['view'].find_withtag('bar'); g['draw_bar']()
check('nothing is drawn again without a change', g['view'].find_withtag('bar') == before)
g['film'] = stale = new(5); g['start'](now['file']); wait(1); check('a new video starts from a clean state', g['film'] is not stale)
t = {'__name__': 'tvfind'}; exec(open(root_dir + '/bin/tvfind').read(), t)
t['save']('TV_ID', 'abc-1'); t['search'] = lambda: {'9.9.9.8': ('Other', 'X', 'zzz'), '9.9.9.9': ('Cosmos', 'Vestel', 'abc-1')}
check('the TV is found at a new address', t['main']('--update') == 0 and 'TV_HOST=9.9.9.9' in open(run + '/config').read() and "TV_NAME='My TV'" in open(run + '/config').read())
sys.stdout.flush(); os._exit(fails)
