# 3. Design the pages (from scratch)

Use this if you want your own pages instead of `config/layout.json`. PhoneBox is installed and the phone connected.

1. Read docs/GUIDE.md from the PhoneBox repository to see the widgets, templates and options.
2. Back up `%APPDATA%\PhoneBox\config.json`.
3. Ask me what I use the PC for (study, coding, music, work...) and propose pages with the built-in widgets only:
   which widgets go on each page, where on the 12x6 grid, and why. For data that a script will send later, leave
   "Pushed value" widgets with clear keys (for example `mails.resumen`).
4. When I approve, apply it live with `PUT http://127.0.0.1:8765/api/settings` (send the whole config read from
   disk) or guide me through the web editor at http://127.0.0.1:8765, whichever is safer.
5. Calendar: explain how to get the private ICS link of my Google Calendar and where to paste it. That link is
   private: do not save it in any file outside PhoneBox's config.
6. Add useful rules and show them to me before saving, for example: VS Code in front -> Dev page; a calendar event
   with "Exam" or "Deadline" -> Study page.
7. Take a screenshot of every page from the phone and fix what does not read well from half a meter away.
