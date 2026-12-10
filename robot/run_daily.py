"""Point d'entrée du robot ACTU, lancé chaque matin par GitHub Actions (et à la demande).

    python robot/run_daily.py                        # seulement si la mise à jour du jour est due (voir due.py)
    python robot/run_daily.py --force                # mise à jour immédiate de tout
    python robot/run_daily.py --force --only news    # les articles seulement (bouton « Mettre à jour » d'ACTU)
"""
import argparse
import sys
import traceback
from datetime import datetime, time as dtime, timedelta

import arte
import due
import fulltext
import news
import replays
import research
import scenes
import social
import stories
import translate
from common import DATA, PARIS, iso, log, now_paris, read_json, write_json
from news import day_path

UPDATE_HOUR = due.UPDATE_HOUR


def step(name, fn, *args):
    try:
        return fn(*args)
    except Exception:
        log(f"ÉCHEC de l'étape {name} :")
        traceback.print_exc()
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="mettre à jour même si ce n'est pas l'heure")
    ap.add_argument("--only", choices=["news", "traduction", "replays", "arte", "research"], help="une seule partie")
    args = ap.parse_args()

    now = now_paris()
    index_path = DATA / "index.json"
    index = read_json(index_path, {})
    if not args.force:
        go, why = due.is_due(index, now)
        log(why)
        if not go:
            return 0

    failed = []
    if args.only in (None, "news"):
        res = step("articles", news.build)
        if res is None:
            return 1
        built, failed = res
        recent = [datetime.fromisoformat(d).date() for d in sorted(p.stem for p in (DATA / "days").glob("*.json"))[-3:]]
        for d in recent:  # scènes pixel art (règles éventuellement modifiées)
            ed = read_json(day_path(d))
            if ed and scenes.refresh(ed):
                write_json(day_path(d), ed)
        step("réseaux sociaux", social.update, recent)
        step("lecture intégrale", fulltext.update, recent)
        tr = translate.Translator()
        step("traduction", translate.update, recent, tr)
        step("scénarios", stories.update, recent, tr)
    if args.only == "traduction":  # traduction et schémas seulement (essais)
        recent = [datetime.fromisoformat(d).date() for d in sorted(p.stem for p in (DATA / "days").glob("*.json"))[-3:]]
        tr = translate.Translator()
        step("traduction", translate.update, recent, tr)
        step("scénarios", stories.update, recent, tr)
    if args.only in (None, "replays"):
        step("replays", replays.update)
    if args.only in (None, "arte"):
        step("ARTE", arte.update)
    if args.only in (None, "research"):
        step("recherche", research.update, args.only == "research")

    days = sorted((p.stem for p in (DATA / "days").glob("*.json")), reverse=True)
    tomorrow = datetime.combine(due.due_day(now) + timedelta(days=1), dtime(UPDATE_HOUR), PARIS)
    index.update({"updated": iso(now), "next": iso(tomorrow), "days": days})
    if args.only is None:  # la mise à jour complète du jour est faite (une mise à jour des articles seuls ne compte pas)
        index["last_run"] = due.due_day(now).isoformat()
    if args.only in (None, "news"):
        index["feeds_failed"] = len(failed)
    write_json(index_path, index, pretty=True)
    log(f"Terminé : {len(days)} éditions disponibles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
