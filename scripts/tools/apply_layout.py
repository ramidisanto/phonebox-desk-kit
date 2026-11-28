"""Applies this kit's layout (pages, shortcuts, rules, look, night mode) on top of your own PhoneBox config.

Your private sections (LAN tokens, calendars, weather, cameras, ...) are kept as they are. A backup of the config is
written first, and the result is loaded live through the agent (PUT /api/settings), so no restart is needed.

  python apply_layout.py              apply config/layout.json
  python apply_layout.py --dry-run    only show what would change and which values you still have to fill in
"""

import argparse
import copy
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LAYOUT_FILE = REPO / "config" / "layout.json"
DEFAULT_CONFIG = Path(os.environ.get("APPDATA", "")) / "PhoneBox" / "config.json"
SETTINGS_URL = "http://127.0.0.1:8765/api/settings"
REPLACED_SECTIONS = ("pages", "shortcuts", "rules", "night")
LOOK_KEYS = ("theme", "accent", "appearance", "idleReturnSec", "touchGraceSec")
TO_FILL = re.compile(r"YOUR[-_]")
ENV_VAR = re.compile(r"%([A-Za-z_][A-Za-z0-9_]*)%")


def merge_layout(config: dict, layout: dict) -> dict:
    """A new config: the layout's pages, shortcuts, rules and night mode, plus its look keys inside display."""
    merged = copy.deepcopy(config)
    for section in REPLACED_SECTIONS:
        if section in layout:
            merged[section] = copy.deepcopy(layout[section])
    look = {k: copy.deepcopy(v) for k, v in layout.get("display", {}).items() if k in LOOK_KEYS}
    merged["display"] = {**merged.get("display", {}), **look}
    return merged


def resolve_placeholders(layout: dict, repo: Path, env: dict[str, str]) -> dict:
    """Replaces {REPO} with the kit's folder and %VAR% with environment variables, in every string."""
    def resolve(value):
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        if isinstance(value, str):
            text = value.replace("{REPO}", str(repo))
            return ENV_VAR.sub(lambda m: env.get(m.group(1), m.group(0)), text)
        return value
    return resolve(layout)


def unresolved_placeholders(layout: dict) -> list[str]:
    """Values still marked YOUR-... (for example the address of your university's LMS)."""
    found = []

    def walk(value, path):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, f"{path}.{k}" if path else k)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                walk(v, f"{path}[{i}]")
        elif isinstance(value, str) and TO_FILL.search(value) and "options.html" not in path:
            found.append(f"{path} = {value}")

    walk(layout, "")
    return found


def layout_problems(merged: dict) -> list[str]:
    """Reasons not to apply a merged config (checked before any backup or change)."""
    pages = merged.get("pages")
    if not isinstance(pages, list) or not pages:
        return ["the result has no pages"]
    return []


def put_settings(config: dict) -> bool:
    body = json.dumps(config, ensure_ascii=True, indent=2).encode("utf-8")
    request = urllib.request.Request(SETTINGS_URL, data=body, method="PUT",
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, OSError) as exc:
        print(f"The PhoneBox agent did not answer ({exc}).", file=sys.stderr)
        return False


def upload_icon(shortcut_id: str, svg: Path) -> None:
    """A custom picture for a shortcut whose program has no good icon of its own (the agent stores it)."""
    request = urllib.request.Request(f"http://127.0.0.1:8765/api/settings/shortcut-icon?id={shortcut_id}",
                                     data=svg.read_bytes(), method="POST", headers={"Content-Type": "image/svg+xml"})
    try:
        urllib.request.urlopen(request, timeout=15).close()
        print(f"Icon uploaded for '{shortcut_id}'.")
    except (urllib.error.URLError, OSError) as exc:
        print(f"Could not upload the icon for '{shortcut_id}' ({exc}).", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="PhoneBox config.json to update")
    parser.add_argument("--dry-run", action="store_true", help="show the result without applying it")
    args = parser.parse_args()

    layout = resolve_placeholders(json.loads(LAYOUT_FILE.read_text(encoding="utf-8")), REPO, dict(os.environ))
    config = json.loads(args.config.read_text(encoding="utf-8"))
    merged = merge_layout(config, layout)
    problems = layout_problems(merged)
    if problems:
        print("Not applied:", "; ".join(problems), file=sys.stderr)
        return 1
    pending = unresolved_placeholders(merged)
    print("Pages:", ", ".join(p.get("title", p.get("id", "?")) for p in merged["pages"]))
    print("Shortcuts:", ", ".join(s.get("label", s.get("id", "?")) for s in merged.get("shortcuts", [])))
    for item in pending:
        print("  still to fill in:", item)
    if args.dry_run:
        return 0

    backup = args.config.with_name(f"config.json.before-kit-{datetime.now():%Y%m%d-%H%M%S}")
    shutil.copyfile(args.config, backup)
    print("Backup:", backup)
    if put_settings(merged):
        upload_icon("mic", REPO / "scripts" / "widgets" / "icon-mic.svg")
        print("Applied live. Check the panel on the phone (new icons show after the PhoneBox app restarts).")
        return 0
    print("Start the PhoneBox agent and run this again (nothing was changed).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
