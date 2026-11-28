# 4. University (Moodle / LMS) calendar on the panel

I want my study page to show my university's deadlines without typing them by hand.

1. Guide me to get the calendar URL from Moodle: Calendar -> Export calendar -> "All courses" and
   "Recent and upcoming events" -> Get calendar URL.
2. That URL carries a personal key. I will save it in `secrets\lms-calendar-url.txt`. Read it from there and add
   it to PhoneBox's calendars (Agenda) without printing it and without copying it anywhere else.
3. Download it once and tell me how many events it has and their date range (never print the URL).
4. Check that the Agenda and "Next up" widgets show the deadlines, and add a button that opens my LMS in the browser
   (`lms` shortcut in `config/layout.json`).
5. Optional, only if my university allows it: Moodle's web services API (read-only functions such as
   `core_calendar_get_action_events_by_timesort`) for submissions, new material and announcements. Never store my
   username or password. If my university uses single sign-on and there is no token, we stay with the calendar.
