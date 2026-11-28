# 7. Refinements: shortcuts, tap-to-open mails and design

Do one part at a time and show me the design before implementing each one.

**A. Shortcut deck.** Show me the current shortcuts. Ask which ones I use; add the apps I have shortcuts for on the
desktop, websites I open every day, and a mic mute button (`scripts/audio`). Programs work best pointing at their
`.exe`: PhoneBox takes the icon from it (a `.lnk` gives a generic icon). For anything without a good icon, upload an
SVG with `POST /api/settings/shortcut-icon?id=<id>`.

**B. Mails you open with one tap.** "Pushed value" lists cannot be tapped, so the mail list is a Custom HTML widget
(`scripts/widgets/mail-cards.html`) that calls `phonebox.run('abrir-mail', N)`. The `abrir-mail` shortcut runs
`open_mail.py N`, which looks up mail N in a list kept on the PC and opens it in Gmail. The panel never receives
mail ids or links.

**C. Design.** PhoneBox has no free CSS, but it has: `display.theme` (default, amoled, midnight, warm, graphite),
`display.accent`, and `appearance` (global in `display.appearance`, per page or per widget) with style, font,
fontScale (50-200), radius, gap, padding, pagePadding, border and shadow (booleans). Propose 2 or 3 looks for a
small LCD seen from half a meter, apply each one live, screenshot the phone, and let me choose.

Notes from building it:
- Custom HTML runs in a sandboxed iframe. Pushed values arrive as `{data: <payload>, at, expiresAt}`.
- The phone app caches shortcut icons in memory: restart the app to see new ones.
