# Set up this kit on my PC and phone

Give this prompt to an AI coding agent (Claude Code, Cursor, Copilot agent, ...) opened in the folder where you
cloned `phonebox-desk-kit`. Follow `prompts/RULES.md` at every step.

I want to turn an old Android phone into a desk panel for this Windows PC, using PhoneBox
(https://github.com/ersinkoc/phonebox) and the layout and scripts in this repository.

1. **PhoneBox.** If it is not installed yet, follow `prompts/01-install-phonebox.md` and then
   `prompts/02-connect-phone.md`. Confirm the agent answers on http://127.0.0.1:8765 and the phone shows the panel.
2. **Layout.** Run `python scripts/tools/apply_layout.py --dry-run` and show me the pages, shortcuts and the values
   I still have to fill in (for example my university's LMS address in `config/layout.json`). When I approve, run it
   without `--dry-run`. It keeps my tokens, calendars and weather, and makes a backup first.
3. **Shortcuts.** Check that every shortcut points to a program that exists on this PC (Claude, Spotify, Postman,
   Discord, Docker). Remove or fix the ones I don't have. Then restart the PhoneBox app on the phone so the icons
   load (see "Restarting the phone app" in the README).
4. **Calendar (optional).** Help me add my Google Calendar and my university's LMS calendar as ICS links in
   PhoneBox (Settings, Agenda). Those links are private: never print them or save them anywhere else.
5. **Mail report (optional).** Follow `prompts/05-mail-report.md`, but reuse `scripts/mails` from this repo instead
   of writing it again: create the venv from `scripts/mails/requirements.txt`, run the tests, guide me through the
   Google Cloud OAuth setup (read-only Gmail), do a `--dry-run --limit 20` and show me the result before scheduling it.
6. **Mic button (optional).** Explain what `scripts/audio/toggle-mic.ps1` does and test it twice (mute, unmute).
7. **Phone only as a panel (optional).** Follow `prompts/06-phone-only-panel.md`.

At the end, take a screenshot of each page (`adb exec-out screencap -p > page.png`) and tell me what is left.
