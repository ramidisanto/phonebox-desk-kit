# phonebox-desk-kit

**Turn an old Android phone into a desk panel for your PC: clock, music, calendar, Gmail triage with AI, system
stats, a shortcut deck and a mic mute button, all on the phone sitting next to your keyboard.**

Built on top of [PhoneBox](https://github.com/ersinkoc/phonebox) by [@ersinkoc](https://github.com/ersinkoc), which
does the heavy lifting (the Android app, the PC agent, 120+ widgets). This repository is my setup on a Moto G9 Power:
the layout, the scripts that feed it, and the step-by-step prompts so you (or your AI agent) can build the same thing
on your own phone and make it yours.

> 🇪🇸 [Leer en español](README.es.md)

<p align="center"><img src="docs/photo-desk.jpg" alt="The phone on its stand below the monitor, showing the shortcut deck" width="520"></p>

![Home page](docs/screenshots/1-inicio.png)

| Shortcuts | Mails | Study |
|---|---|---|
| ![](docs/screenshots/2-atajos.png) | ![](docs/screenshots/3-mails.png) | ![](docs/screenshots/4-facu.png) |
| **Music** | **Dev** | **PC** |
| ![](docs/screenshots/5-musica.png) | ![](docs/screenshots/6-dev.png) | ![](docs/screenshots/7-pc.png) |

🎬 [Video: walking through the pages](docs/panel-demo.mp4) · the night page: ![](docs/screenshots/8-noche.png)

*(Screenshots use made-up mails from `scripts/demo/push_demo.py`. The panel labels are in Spanish; see
[Customize](#customize).)*

## What each page does

| Page | What it shows |
|---|---|
| **Inicio** (Home) | Big clock, weather, Spotify controls, next calendar event and the unread mails as cards |
| **Atajos** (Shortcuts) | 16 keys that open apps and sites on the PC (Claude, Gmail, GitHub, Spotify, Docker, ...) and a **mic mute** key with an "on air" strip |
| **Mails** | Your unread Gmail as cards and a counter, no AI needed (optional AI labels: company replies, job offers, alerts, logins, LinkedIn, university). **Tap a card to open that mail in Gmail on the PC; swipe it away to mark it read** |
| **Facu** (Study) | Agenda with Google Calendar + the university's Moodle calendar, "next up", a daily checklist and a button to the campus |
| **Música** | Now playing, synced lyrics, a spectrum analyzer and the PC volume |
| **Dev** | Claude Code sessions (approve permissions from the phone), Claude quota, CPU, GitHub, a trackpad and voice dictation into the PC |
| **PC** | CPU, GPU and RAM rings, disks, a 90-second chart and the heaviest apps, which you can close with a tap |
| **Noche** (Night) | A large digital clock with the date in Spanish, the moon phase, battery care and the 7-day forecast |

Rules switch pages by themselves: VS Code in front → Dev; a calendar event with "Parcial" or "Entrega" (exam,
deadline) → Study; Claude Code asking for permission → Dev. From 00:30 to 07:30 the screen dims to a night clock.

## What's in this repo

```
config/layout.json          the 8 pages, shortcuts, rules, theme and night mode (no personal data)
scripts/tools/apply_layout.py   applies that layout on top of YOUR PhoneBox config (keeps your tokens and calendars)
scripts/mails/              Gmail report: Gmail metadata → panel cards, optional AI labels (tested)
scripts/widgets/            Custom HTML widgets: mail cards (tap to open, swipe to dismiss), clock (es), moon (es), icons
scripts/audio/              mic mute toggle for the default Windows microphone
scripts/demo/push_demo.py   made-up mails to try the panel without a Gmail account
prompts/                    step-by-step prompts for an AI agent, with safety rules
docs/debloat.md             leaving the phone only as a panel (reversible) + kiosk mode
```

## Requirements

- Windows 10/11 PC (the mail and mic scripts are Windows-only; PhoneBox itself also runs on Linux and macOS).
- An Android 7+ phone with USB debugging, and a USB cable. Mine is a Moto G9 Power (Android 11).
- [PhoneBox](https://github.com/ersinkoc/phonebox) installed (step 1 below) and `adb`.
- Python 3.11+.
- For the mail report: a Google account and a Google Cloud project (free). Optional: the
  [Claude Code CLI](https://docs.claude.com/en/docs/claude-code), only if you want AI labels on the mails
  (`--classifier claude`; it uses your Claude plan).

## Quick start

1. **Install PhoneBox and connect the phone** — follow [prompts/01-install-phonebox.md](prompts/01-install-phonebox.md)
   and [prompts/02-connect-phone.md](prompts/02-connect-phone.md) (or PhoneBox's own README).
2. **Clone this repo and create the Python environment**
   ```powershell
   git clone https://github.com/ramidisanto/phonebox-desk-kit.git
   cd phonebox-desk-kit
   py -m venv scripts\mails\.venv
   scripts\mails\.venv\Scripts\python -m pip install -r scripts\mails\requirements.txt
   scripts\mails\.venv\Scripts\python -m pytest        # 126 tests
   ```
3. **Apply the layout** (dry run first: it lists the pages, shortcuts and anything you still have to fill in)
   ```powershell
   scripts\mails\.venv\Scripts\python scripts\tools\apply_layout.py --dry-run
   scripts\mails\.venv\Scripts\python scripts\tools\apply_layout.py
   ```
   It backs up `%APPDATA%\PhoneBox\config.json`, keeps your LAN tokens, calendars and weather, and loads the result
   live. Then edit the `lms` shortcut (your university's campus URL) and remove shortcuts for apps you don't have.
4. **Try the mail widgets with fake data**: `scripts\mails\.venv\Scripts\python scripts\demo\push_demo.py`
5. **Optional: the real Gmail report** — see [Mail report](#mail-report).
6. **Optional: phone only as a panel + kiosk mode** — see [docs/debloat.md](docs/debloat.md).

New shortcut icons appear after restarting the PhoneBox app on the phone (the app caches icons). See
"Restarting the phone app" in [docs/debloat.md](docs/debloat.md#restarting-the-phone-app-without-breaking-kiosk-mode).

## Set it up with your AI agent

Open the cloned folder in Claude Code (or Cursor, Copilot agent, ...) and paste
[prompts/00-setup-this-kit.md](prompts/00-setup-this-kit.md). It walks the agent through installing PhoneBox,
applying the layout, the calendar, the Gmail report and kiosk mode, asking you before each step, under the rules in
[prompts/RULES.md](prompts/RULES.md). The numbered prompts are the phases I followed to build it from scratch, if you
want to design your own pages instead.

## Mail report

`scripts/mails/main.py` runs every 30 minutes and when you sign in to Windows (Task Scheduler). At sign-in it waits
up to 5 minutes for the PhoneBox agent to answer before reading the mails. Each run:

1. Reads the inbox metadata of the last 7 days: sender, subject, snippet and unread flag. Never the body.
2. **No AI by default** (`--classifier none`): mails are shown unlabeled, every new unread mail sends a vibrating
   notification, and the counter shows "No leídos" / "Accesos". Nothing is sent to any AI service.
   With `--classifier claude`, only the new mails are labeled (company, offer, alert, login, LinkedIn, university,
   noise) with `claude -p` **with no tools, no MCP servers and no user settings**, sending sender, subject and
   snippet. E-mails are treated as data and the JSON answer is validated against a schema. Noise is hidden from the
   cards and only company replies, alerts and logins vibrate. This uses your Claude plan on every run with new mails.
3. Pushes `mails.resumen` (cards) and `mails.contador` (counter) to the panel.
4. Login/verification mails only show "Llegó un acceso de <service>" in both modes: the subject is never stored or
   shown, and a fixed rule catches codes without any AI.
5. **Tap a card** and the PC opens that mail in Gmail (`open_mail.py N`); **swipe a card sideways** to dismiss it
   (`dismiss_mail.py N`). Either way the mail is **marked as read in Gmail** and its card disappears. The phone only
   knows a card number plus the version of the list it shows; a gesture on a list the PC already replaced is refused
   ("La lista cambió") instead of reaching a different mail. The Gmail ids stay in `scripts/mails/data/`.

Gmail access is `gmail.modify`, used for one call only: removing the `UNREAD` label (you can mark the mail unread
again in Gmail). Nothing in this repo archives, deletes, sends or replies to mail.

Setup:

1. In Google Cloud: create a project, enable the Gmail API, configure the OAuth consent screen (add yourself as a test
   user, or publish the app so the token does not expire every 7 days) and create an OAuth client of type
   **Desktop app**. Save its JSON as `secrets\gmail_credentials.json` in the repo folder.
2. `cd scripts\mails` and run `.venv\Scripts\python main.py --auth`. The browser opens for consent ("read, compose
   and send" is how Google words `gmail.modify`; the code only marks mails as read). Then
   `.venv\Scripts\python main.py --dry-run --limit 20` prints your last 20 mails as the panel would show them,
   sending nothing. A token made by an older version (read-only) asks for `--auth` again.
3. Run `.venv\Scripts\python main.py` once, then schedule it (every 30 minutes and at sign-in):
   ```powershell
   $dir = (Resolve-Path scripts\mails).Path
   $action = New-ScheduledTaskAction -Execute "$dir\.venv\Scripts\pythonw.exe" -Argument "main.py" -WorkingDirectory $dir
   $every30 = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 30)
   $atSignIn = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"; $atSignIn.Delay = "PT1M"
   $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
   Register-ScheduledTask -TaskName "PhoneBox Mails" -Action $action -Trigger @($every30, $atSignIn) -Settings $settings
   ```
   For AI labels use `-Argument "main.py --classifier claude"` (needs the Claude Code CLI signed in).
   Pause it with `Disable-ScheduledTask -TaskName "PhoneBox Mails"`, remove it with `Unregister-ScheduledTask`.
4. Optional, with `--classifier claude`: set `PHONEBOX_JOB_TRACKER` to a CSV with columns `company,role,status`;
   when a company replies, the notification suggests updating that application's status (the CSV is never edited).

## Customize

- **Pages, shortcuts, rules, theme**: edit `config/layout.json` and run `apply_layout.py` again, or use PhoneBox's
  editor at http://127.0.0.1:8765. Look options: `display.theme` (default, amoled, midnight, warm, graphite),
  `display.accent`, and `appearance` (global, per page or per widget): style, font, fontScale, radius, gap, padding.
- **Language**: the panel texts of this kit are in Spanish. Change the category labels in
  `scripts/mails/mails/panel.py` (`LABELS`) and the texts in `scripts/widgets/*.html`; PhoneBox's own widgets follow
  its language setting.
- **Mail categories**: `CATEGORIES` in `scripts/mails/mails/models.py` and the definitions in
  `scripts/mails/mails/classify.py`.
- **Custom HTML widgets**: they run in a sandboxed iframe and receive data through `phonebox.on('push', fn)`; pushed
  values arrive as `{data, at, expiresAt}`. Use `textContent`, never `innerHTML`, for anything that comes from outside.
- **Mic button**: `scripts/audio/toggle-mic.ps1 -Status` shows which microphone it controls (the Windows default).

## Security and privacy

- No secrets in the repo: `secrets/` and `scripts/mails/data/` are git-ignored, and the layout has no tokens,
  calendar links or paths of mine.
- Gmail access reads metadata only and its one write is marking a mail as read; no AI by default (the optional
  classifier runs with no tools); mail text is rendered as text.
- The panel never receives Gmail ids or links; `open_mail.py` only opens `https://mail.google.com/...#all/<hex id>`.
- Everything stays on your PC and the phone over USB. The only outside calls are Gmail, the Claude CLI (only with
  `--classifier claude`) and the lyrics lookup (LRCLIB, song title only).
- The code went through a security review; see the tests in `scripts/mails/tests`.

## Credits

- [PhoneBox](https://github.com/ersinkoc/phonebox) by [@ersinkoc](https://github.com/ersinkoc) (MIT): the app, the agent and the widgets. This kit
  only adds a layout, scripts and widgets on top of it.
- Built with [Claude Code](https://docs.claude.com/en/docs/claude-code), phase by phase, with TDD.

## License

[MIT](LICENSE)
