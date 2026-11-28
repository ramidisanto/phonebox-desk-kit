"""Sends made-up mails to the panel, to try the mail widgets (or take screenshots) without a Gmail account.

  python push_demo.py                      the default look (no AI labels)
  python push_demo.py --classifier claude  the look with AI labels

The next real run of scripts/mails/main.py replaces them. Demo cards are not tied to real mails, so tapping one
opens nothing useful.
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mails"))

from mails.panel import PANEL_URL, build_contador, build_resumen, card_ids, post_json  # noqa: E402
from mails.state import StoredMail  # noqa: E402

# (category, sender, subject, service, minutes ago) -- all fictional
DEMO_MAILS = [
    ("empresa", "Nimbus Labs Talent <talent@nimbuslabs.example>", "Entrevista técnica: confirmá tu horario", None, 12),
    ("acceso", "GitHub <noreply@github.example>", "", "GitHub", 25),
    ("alerta", "Render <alerts@render.example>", "Deploy failed: api-prod", None, 48),
    ("oferta", "LinkedIn Empleos <jobs@linkedin.example>", "Backend Developer Jr en Acme Cloud", None, 95),
    ("facu", "Campus Virtual <campus@uni.example>", "Nueva entrega publicada: TP 3 - Redes", None, 180),
    ("linkedin", "Ana Pérez <invitations@linkedin.example>", "Ana Pérez te envió una invitación", None, 300),
]


def _shown_category(category: str, mode: str) -> str:
    # without AI every mail is a plain "mail"; access mails are still caught by the local rule
    return category if mode == "claude" or category == "acceso" else "mail"


def demo_payloads(now: datetime, mode: str = "none") -> dict[str, dict]:
    state = {
        f"demo{i}": StoredMail(_shown_category(category, mode), None, service, sender, subject, now.isoformat(),
                               received_at=(now - timedelta(minutes=minutes)).isoformat())
        for i, (category, sender, subject, service, minutes) in enumerate(DEMO_MAILS)
    }
    unread = set(state)
    return {"mails.resumen": build_resumen(state, card_ids(state, unread, mode)),
            "mails.contador": build_contador(state, unread, mode)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--classifier", choices=("none", "claude"), default="none", help="which look to show")
    mode = parser.parse_args().classifier
    sent = [post_json(f"{PANEL_URL}/api/push/{key}", payload)
            for key, payload in demo_payloads(datetime.now(timezone.utc), mode).items()]
    print("Demo mails sent to the panel." if all(sent) else "The PhoneBox agent did not answer.")
    return 0 if all(sent) else 1


if __name__ == "__main__":
    sys.exit(main())
