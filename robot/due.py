"""Faut-il faire la mise à jour du jour ? Vérifié en quelques secondes, avant d'installer quoi que ce soit.

La mise à jour quotidienne est due à partir de 10h (heure de Paris). GitHub lance parfois ses tâches planifiées avec
plusieurs heures de retard, parfois après minuit : avant 10h, c'est donc encore la mise à jour de la veille qui est due,
si elle n'a pas été faite.

    python robot/due.py            # écrit go=true ou go=false (pour GitHub Actions) et explique pourquoi
    python robot/due.py --force    # go=true
"""
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

UPDATE_HOUR = 10
PARIS = ZoneInfo("Europe/Paris")
INDEX = Path(__file__).resolve().parent.parent / "app" / "data" / "index.json"


def due_day(now):
    """Le jour dont la mise à jour quotidienne est attendue : aujourd'hui après 10h, sinon la veille."""
    return now.date() if now.hour >= UPDATE_HOUR else now.date() - timedelta(days=1)


def is_due(index, now):
    day = due_day(now).isoformat()
    if (index.get("last_run") or "") >= day:
        return False, f"Il est {now:%H:%M} à Paris : la mise à jour du {day} est déjà faite."
    return True, f"Il est {now:%H:%M} à Paris : mise à jour du {day} à faire."


def main():
    if "--force" in sys.argv[1:]:
        go, why = True, "Mise à jour demandée."
    else:
        try:
            index = json.loads(INDEX.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            index = {}
        go, why = is_due(index, datetime.now(PARIS))
    print(why)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"go={'true' if go else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
