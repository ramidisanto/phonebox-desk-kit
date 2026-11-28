# 1. Install PhoneBox on the PC

I want to install PhoneBox on this PC. The phone may not be connected yet; that comes next.

1. Check that this terminal is NOT running as administrator.
2. Check whether I have adb (on the PATH or in `%LOCALAPPDATA%\Android\Sdk\platform-tools`) and tell me its version.
3. Run the installer in dry-run mode first, changing nothing, and summarize what it would do:
   `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ersinkoc/phonebox/main/setup.ps1))) -DryRun -Yes -NoPhone`
4. If everything looks fine, ask me, then install it for real:
   `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ersinkoc/phonebox/main/setup.ps1))) -Yes -NoPhone -NoAutostart`
5. Check that the agent is running and answers on http://127.0.0.1:8765.

When you are done, tell me I can connect the phone.
