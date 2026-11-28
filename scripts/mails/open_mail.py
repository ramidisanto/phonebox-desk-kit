"""Opens in the PC browser the mail behind card N of the panel, then marks it as read and removes the card
(PhoneBox shortcut "abrir-mail").

  open_mail.py N     N = 1-based card position sent by the panel widget
"""

import sys

import dismiss_mail
from dismiss_mail import parse_position

__all__ = ["main", "parse_position"]


def main() -> int:
    dismiss_mail.setup_logging()
    return dismiss_mail.run(parse_position(sys.argv[1:]), open_first=True)


if __name__ == "__main__":
    sys.exit(main())
