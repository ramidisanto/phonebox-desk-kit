# 2. Connect the phone

PhoneBox is installed on this PC. I connected my Android phone by USB with USB debugging on.

1. Run `adb devices`. If it says "unauthorized", tell me to accept the prompt on the phone and wait.
   If the phone does not show up, help me diagnose it (cable, port, USB mode "File transfer", vendor drivers).
2. Confirm the Android version and the Android System WebView version.
3. Install the PhoneBox app on the phone by running the installer again, without `-NoPhone`:
   `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ersinkoc/phonebox/main/setup.ps1))) -Yes -NoAutostart`
4. Check that the package `net.oxog.phonebox.deskpanel` is installed and the phone shows the panel connected to the PC.
5. Ask me whether PhoneBox should start with Windows before turning that on.
