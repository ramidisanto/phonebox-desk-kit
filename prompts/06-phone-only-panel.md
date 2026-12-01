# 6. Leave the phone only as a panel (optional)

1. With adb, list the installed apps (system and user) and give me a table: package, what it is, and whether to
   disable it, leave it, or never touch it.
2. Never touch: Android System WebView, Google Play Services, Play Store, System UI, Settings, the keyboard, the
   package installer, the launcher (until PhoneBox is the home screen), PhoneBox, and the Google app if the
   Dictation widget is used (it is the speech recognizer).
3. Use `pm disable-user --user 0` (reversible), never `pm uninstall`. Save the list of what you disabled and the
   command to undo each one (`pm enable`). See `docs/debloat.md`.
4. Disable nothing until I approve the list. Then go in small groups and check the panel still works after each.
5. Then turn on PhoneBox's kiosk options: panel as home screen, pin the screen, keep awake while charging.
   Explain how to get out of kiosk mode.
6. Ask me before turning off automatic updates (`updates.auto`): an update while pinned leaves the phone stuck on
   an empty Recents screen. See "Turn off automatic updates" in `docs/debloat.md`.
