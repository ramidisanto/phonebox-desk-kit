# Leaving the phone only as a panel

A phone that only shows the panel does not need social media, streaming or games running in the background. Disabling
them saves memory, battery and notifications. Everything here is **reversible**: `pm disable-user` hides and stops an
app without uninstalling it, and `pm enable` brings it back.

```powershell
adb shell pm list packages -3                    # apps you installed
adb shell pm list packages -s -e                 # enabled system apps
adb shell pm disable-user --user 0 <package>     # disable one
adb shell pm enable <package>                    # undo
```

Keep a text file with every package you disable and its `pm enable` line. Disable in small groups and check the
panel still works after each one.

## Never touch

| Package | Why |
|---|---|
| `com.google.android.webview` | Draws the whole panel (check with `adb shell dumpsys webviewupdate`) |
| `com.google.android.gms`, `com.google.android.gsf`, `com.android.vending` | Play Services and Play Store |
| `com.android.systemui`, `com.android.settings`, `com.android.shell` | System UI, Settings, adb itself |
| keyboard (e.g. `com.google.android.inputmethod.latin`) | You need it to type |
| `com.google.android.packageinstaller`, `com.google.android.permissioncontroller` | Installs and permissions |
| your launcher (e.g. `com.motorola.launcher3`) | Until PhoneBox is the home screen, and as a way back |
| `com.google.android.googlequicksearchbox` | Speech recognizer used by the Dictation widget |
| `net.oxog.phonebox.deskpanel` | PhoneBox |
| phone, contacts, clock, telephony and vendor (Qualcomm, providers) packages | Emergency calls, alarms, radio |

## What I disabled (73 apps on a Moto G9 Power, Android 11)

| Group | Examples |
|---|---|
| Social media | Facebook (+ its `appmanager`/`services`/`system`), Instagram, TikTok, X, BeReal, Discord |
| Streaming | Netflix, Disney+, Prime Video, Twitch, YouTube, YouTube Music, the phone's Spotify |
| Games and sports | FIFA, Futbin, OneFootball |
| Delivery, travel, misc | Rappi, PedidosYa, Uber, VPN apps, Yahoo Mail |
| Google apps a panel doesn't use | Drive, Docs, Sheets, Slides, Fit, Meet, Photos, Maps, Gmail, Assistant, Calendar app, Calculator |
| Vendor (Motorola) | FM radio, Moto app, Moto Display (wakes the screen), Game mode, Help, Demo, wallpapers, camera |
| Others | WhatsApp, Chrome (WebView is separate), vendor updater (`fota`) |

Some vendor packages are protected (`Cannot disable a protected package`); leave those alone.

## Kiosk mode

In PhoneBox settings (http://127.0.0.1:8765, Display): turn on **home screen**, **pin** and **keep awake**.

- To leave it from the PC: turn off pin and home screen in the same place.
- From the phone (gesture navigation): swipe up and hold to unpin. Your launcher is still there:
  Settings > Apps > Default apps > Home app.

### Restarting the phone app without breaking kiosk mode

`adb shell am force-stop` while pinned can leave the vendor launcher pinned instead of the panel. Instead:

```powershell
adb shell am force-stop net.oxog.phonebox.deskpanel
adb shell am task lock stop
adb shell am start -n net.oxog.phonebox.deskpanel/.MainActivity
```

Then turn PhoneBox's **pin** off and on again (if it does not pin the first time, repeat once the app has loaded).

### Turn off automatic updates

With `updates.auto` on, the agent installs new phone app versions by itself. Android stops the pinned app to
install it and pins the vendor's empty Recents screen instead: "No recent items" plus a "to unpin, swipe up and
hold" toast that never goes away, and the screen ignores touches (`adb logcat` shows a loop of
`Attempted Lock Task Mode violation`). `adb shell dumpsys activity exit-info net.oxog.phonebox.deskpanel` shows
the cause as `stop ... due to installPackageLI`.

Set `updates.auto` to `false` in `%APPDATA%\PhoneBox\config.json` (or with `PUT /api/settings`). Note that this
also stops the PC agent from updating itself. Update by hand from http://127.0.0.1:8765 and then run the restart
steps above.
