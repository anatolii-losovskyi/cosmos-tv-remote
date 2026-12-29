<img src="docs/icon.svg" width="96" alt="">

# Cosmos TV Remote

Play videos from a Linux laptop on an Android TV with a right-click, and control playback from a small remote window. The file stays on the laptop: VLC on the TV streams it over your home network.

<img src="docs/remote.png" width="230" alt="Remote window">

Tested on one TV: a Hitachi with Android TV 11 (Vestel Cosmos), with Ubuntu and GNOME Files. Other Android TVs with VLC may work. [Details](#tested-on)

This is an unofficial project, not affiliated with or endorsed by Hitachi, Vestel, Google or VideoLAN. Their names belong to their owners.

## 1. Prepare the TV

1. Connect the TV and the laptop to the same router. The TV can use a cable and the laptop Wi-Fi. A guest network usually will not work.
2. Install **VLC** from Google Play on the TV. Open it once and finish the welcome screens.
3. Open **Settings > System > About** and press OK on **Android TV OS build** seven times, until the TV says that you are a developer. On some TVs the path is **Device Preferences > About > Build**.
4. Go back to **System > Developer options** and turn on **USB debugging**. Menu names can differ slightly.

## 2. Install on the laptop

```bash
sudo apt install adb rclone curl ffmpeg python3-tk libnotify-bin git
git clone https://github.com/anatolii-losovskyi/cosmos-tv-remote.git
cd cosmos-tv-remote
./install.sh
```

The installer looks for the TV on your network. If it finds several devices, or none, give it the address:

```bash
./bin/tvfind                                  # list TVs: address, name, maker, ID
./install.sh 192.168.1.50 "Hitachi Cosmos"   # address and the name shown on the remote
```

You can also find the address on the TV under **Settings > Network & Internet**, in the details of the current connection.

## 3. Allow the laptop to control the TV

```bash
adb connect 192.168.1.50:5555
adb devices
```

Replace `192.168.1.50` with the address of your TV, which the installer shows. Do this while the TV is on and you can see its screen: a question appears there for a short time. Tick **Always allow from this computer** and confirm. `adb devices` must then show `device`, not `unauthorized`.

## 4. Use it

- **Play a video:** right-click it in Files, then **Scripts > Play on TV**. The remote opens by itself.
- **Jump to any part:** click or drag the bar on the remote. It appears when an app on the TV plays something and reports its length. That includes VLC and, if they report it, apps such as YouTube.
- **Previous and next:** for a video from the laptop they open the previous or next episode in the same folder, found by names such as `S01E02` or `1x02`. In other apps they send the usual previous and next keys, which work in YouTube, for example.
- **Next episode by itself:** when an episode ends, the next one starts if the remote window is open. To turn this off, set `AUTO_NEXT=no` in the settings.
- **Continue watching:** a video starts again where you left it, if the remote window was open. To watch from the beginning, drag the bar to the start.
- **Free memory before a video:** running apps are closed before **Play on TV** starts a video, except VLC. To turn this off, set `CLOSE_APPS_FIRST=no` in the settings.
- **Close all apps:** (a second click is needed while something plays) goes to the home screen, closes the apps you installed and common ones such as YouTube and Netflix, and shows the free memory before and after. System parts are not touched. To keep an app open, add its ID to `KEEP_APPS` in the settings, for example `KEEP_APPS=com.google.android.youtube.tv`. Separate several with commas.
- **Power:** the round button at the top left turns the screen off and on. Turning on works only if the TV keeps its network on in standby or supports Wake-on-LAN. Look for a setting such as networked standby on the TV; a cable is more reliable than Wi-Fi.
- **Restart TV:** click twice. It closes all apps first, so that fewer of them start again by themselves. If the remote cannot connect afterwards, check that USB debugging is still on.
- **Subtitles:** a subtitle file with the same name next to the video is shared too, but loading it automatically has not been tested.
- **Open only the remote:** start **TV Remote** from the app menu.
- **From a terminal:** `~/.local/bin/tvplay film.mkv`, and `~/.local/bin/tvplay --stop` to stop sharing the file.

| Key | Action |
|---|---|
| Space | Play / pause |
| Left, Right | Back / forward 10 seconds |
| Up, Down | Volume |

The laptop does not go to sleep by itself while a file is shared, for up to 6 hours, but closing the lid can still put it to sleep. Press **Stop** when you finish: it also stops sharing the file. If you close the window while a video plays, it asks whether to keep playing; otherwise closing it also stops sharing. If the window stays open, sharing also stops about a minute after you close VLC on the TV. If you select several files, only the first one plays.

## If something does not work

| Problem | What to do |
|---|---|
| `Connection refused` | Turn USB debugging off and on again. If that fails, restart the TV |
| `unauthorized` | Confirm the question on the TV. If it does not appear, use **Revoke USB debugging authorizations** in Developer options and connect again |
| It worked yesterday, but not today | The scripts look for the TV again if its address changes, which can take up to a minute. If that does not help, run `./bin/tvfind`, then `./install.sh NEW_IP` |
| `Cannot reach the TV` | Wake the TV with its own remote and try again |
| `tvfind` finds nothing | Check that both devices are on the same network. A firewall on the laptop can also block the answers: use the address from the TV settings |
| The video sometimes stutters | In VLC on the TV, set **Settings > Advanced > Network caching value** to `5000`. Use 5 GHz Wi-Fi or a cable for the laptop. If the same file also stutters from a USB stick, the TV is too slow for it |
| VLC opens, but there is no video | If a firewall is on, allow the TV: `sudo ufw allow from TV_IP to any port 8090 proto tcp` |
| **Play on TV** is missing | Open `~/.local/share/nautilus/scripts` once in Files |

Settings are in `~/.config/cosmos-tv-remote/config`.

## Security

- USB debugging gives an approved computer wide control over the TV. Approve only computers you know, and turn it off when you do not need it. While it is on, any device on your network can ask to connect.
- The `adb` key of your laptop stays approved on the TV until you revoke it in Developer options.
- For the seek bar, the remote copies a small helper, `tv/tvmedia.jar`, to `/data/local/tmp` on the TV. It runs for a moment with the rights of `adb shell`, reads the length of the video or moves the position, and exits. It does not use the network. Its source is `tv/TvMedia.java`, and `tv/build.sh` rebuilds it. `--uninstall` removes it if the TV is on.
- Only the chosen video and its subtitles are shared, read-only, at a random address. The connection is not encrypted, so use this on a network you trust.
- To continue videos, the names and positions of files you watched are kept on the laptop in `~/.local/state/cosmos-tv-remote/positions.json`. Delete it to forget them.

## Show a Chrome tab or the whole screen

This does not need the scripts or USB debugging. It uses Google Cast, which is built into Chrome and many Android TVs.

1. In Chrome, open the **⋮** menu and choose **Cast**. It can be inside **Save and share**.
2. Click **Sources** and choose **Cast tab** or **Cast screen**.
3. Choose your TV, for example **Cosmos**. For the whole screen, Ubuntu also asks what to share.
4. To stop, click the Cast icon in Chrome and choose **Stop casting**.

| What you want to show | Best way |
|---|---|
| YouTube | The Cast button in the video itself: the TV plays it directly |
| A website, photos, slides | Cast tab |
| Another program | Cast screen |
| A video file on the laptop | **Play on TV** from this project |

Tabs and screens arrive with a delay and can stutter. Protected video, such as Netflix, may show a black picture. Sound may be missing when you cast the whole screen on Linux.

If the TV is not in the list, check that both devices are on the same network and that the TV is on.

## Is the TV itself slow?

See [Make a slow Android TV faster](docs/speed-up-tv.md): how to find the cause, what is safe to turn off and how to undo it.

## Problems and ideas

Open an [issue](https://github.com/anatolii-losovskyi/cosmos-tv-remote/issues). Include your TV model, Ubuntu version and the text at the bottom of the remote. Leave out addresses and file names.

## Alternatives

- [catt](https://github.com/skorokithakis/catt) needs no developer mode and is simpler if your files play over Cast. This project helps when they do not, for example when there is no sound, because VLC decodes the file.
- A DLNA or SMB share opened in VLC on the TV also avoids developer mode. You then pick files with the TV remote.
- The Google TV phone app or [androidtvremote2](https://github.com/tronikos/androidtvremote2) can control the TV without USB debugging, but they do not play files from the laptop.

## Update

Close the remote window, then run this in the `cosmos-tv-remote` folder. Your settings are kept.

```bash
git pull && ./install.sh
```

## Remove

Close the remote window first. This also deletes your settings and saved positions.

```bash
./install.sh --uninstall
```

Then turn off USB debugging on the TV.

## Tests

```bash
./tests/run.sh
xvfb-run tests/remote_test.py   # needs: sudo apt install xvfb
```

The tests use a fake `adb`, so they do not need a TV.

## Change the look

The pictures of the remote are drawn by `assets/build.py`. Edit it, run it (it needs `librsvg2-bin`), then run `./install.sh` again.

## Tested on

| | |
|---|---|
| TV | Hitachi. Android reports the model as `Cosmos` (`Cosmos170`), made by Vestel |
| Platform | Vestel Cosmos170, device `yeoksam`, MediaTek m7322, 1.3 GB RAM |
| System | Android TV 11, build `RTOC.251019.001`, security patch 2025-08-01 |
| Fingerprint | `Vestel/Cosmos170/yeoksam:11/RTOC.251019.001/14296264:user/release-keys` |
| Player on the TV | VLC for Android |
| Laptop | Ubuntu, GNOME Files, connected over Wi-Fi |

All features have been used on this TV, except two: finding the TV at a new address has only been tested with a simulated TV, and loading subtitle files automatically has not been tested.

Other Android TVs with VLC may work, but have not been tested.

## License

[MIT](LICENSE)
