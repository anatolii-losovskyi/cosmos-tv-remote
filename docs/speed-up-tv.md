# Make a slow Android TV faster

These steps were used on one TV: a Hitachi on the Vestel Cosmos platform (`Cosmos170`, device `yeoksam`), Android TV 11, 1.3 GB RAM. Similar TVs are sold under other names, such as Toshiba and JVC. On a different TV some app IDs will not exist or may do something else, so check before you turn anything off.

Nothing here changes the firmware. Everything except removing apps can be undone with a command; a removed app must be installed and signed in to again. If the TV is not yours, ask the owner first.

## Before you start

Turn on USB debugging and connect as described in the [main guide](../README.md#1-prepare-the-tv). Then tell the terminal which TV to use, with your own address:

```bash
TV=192.168.1.50:5555
adb connect $TV
```

## 1. Find the cause

```bash
adb -s $TV shell 'uptime; grep -E "MemAvailable|Swap(Total|Free)" /proc/meminfo; df -h /data; ps -A -o RSS,NAME -k -RSS | head -20'
```

Run it on the home screen, about 10 minutes after the TV was turned on.

| What you see | What it means |
|---|---|
| Low `MemAvailable`, or `SwapFree` close to zero | Not enough memory: continue with step 2 |
| `/data` almost full | Remove apps you do not use |
| An app you never use near the top of the list | A candidate for step 4. Numbers are in KB: 100000 is about 100 MB |
| Many days in `uptime` | Restart first |

A load average around 70 looked alarming on this TV, but the processor was mostly idle, so it was not the cause.

## 2. Restart

```bash
adb -s $TV reboot
```

This empties memory. Do it when the TV becomes slow, or about once a week. Turning the TV off with its remote usually only puts it to sleep.

## 3. Shorten the animations

Menus feel faster, although the TV does the same work.

```bash
adb -s $TV shell 'for k in window_animation_scale transition_animation_scale animator_duration_scale; do settings put global $k 0.5; done'
```

Undo: the same command with `1.0`. Turning off Developer options completely can also reset this. When you finish, turn off only USB debugging.

## 4. Turn off background apps you do not need

These were turned off on this TV:

| App ID | What it is | What you lose |
|---|---|---|
| `com.vestel.vestelreporter` | By its name, reports to the manufacturer | Nothing noticed |
| `com.google.android.katniss` | Google voice search and Assistant | The microphone button, and probably search on the home screen |
| `com.google.android.tvrecommendations` | Recommendations | Some suggestions on the home screen |

Turn off one app at a time, then check the TV remote, volume, channels and HDMI:

```bash
adb -s $TV shell pm disable-user --user 0 com.vestel.vestelreporter
```

Undo:

```bash
adb -s $TV shell pm enable com.vestel.vestelreporter
```

List everything that is turned off. Some of it may have been turned off at the factory, so leave what you do not recognise:

```bash
adb -s $TV shell pm list packages -d
```

## 5. Remove apps you do not use

Streaming apps can stay in memory even when you do not use them. On this TV Spotify took between 75 and 170 MB. See what you installed, then remove what you do not need. This also deletes the app's data and signs you out:

```bash
adb -s $TV shell pm list packages -3
adb -s $TV uninstall com.example.app
```

## Do not turn these off

| App ID | Why |
|---|---|
| `com.mediatek.*` | Channels, HDMI and other TV functions |
| `com.vestel.tv.*` | Remote keys, backlight and the main TV service |
| `com.google.android.gms` | Google Play services |
| `com.google.android.apps.mediashell` | Google Cast |
| `com.google.android.tvlauncher`, `com.android.systemui` | Home screen and system interface |
| `com.google.android.leanbacklauncher.partnercustomizer` | Owners of similar TVs report that the Input key depends on it |
| `fusion.android.tv.demo` | Looks like a shop demo, but on a similar JVC the Input key depended on it |

## What to expect

| | Before | After |
|---|---|---|
| Available memory | 518 MB | 536 MB |
| Swap in use | 326 MB | 210 MB |
| Time since restart | almost 3 days | 1.5 hours |

This is not an exact comparison, because the restart alone explains part of it. Spotify and VLC were open in the second measurement.

The gain in these numbers is small, and the restart may explain it. Nothing adds memory to the TV. If it is still too slow, a separate TV box or stick helps more than further cleaning.

## Firmware

Use only the update in the TV's own menu. We found no custom firmware for this TV. Files from other sites can be fake or meant for a different panel, and a wrong one can leave the TV unusable.

## More lists for the same platform

- [unbloat-android-tv](https://github.com/vzeol/unbloat-android-tv) (in French), tested on a Toshiba
- [cleanyourtv](https://github.com/Gathin23/cleanyourtv/tree/main/examples), lists for many TVs

They turn off more than this page does. We have not tested them.
