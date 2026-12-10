"""Build the external event calendars in data/external/ (public data, committed to the repo).

Downloads F1 and football fixtures from their sources and writes the hand-verified
religious, game-release and university-break calendars. Every time is converted to
Istanbul local time (naive), the same clock as data/processed/messages.pkl.

    python src/build_calendars.py

Sources (also listed in the README's SOURCES section):
  F1 races ............ Jolpica F1 API (Ergast successor)  https://api.jolpi.ca/ergast/f1/<year>.json
  La Liga ............. openfootball/football.json          https://github.com/openfootball/football.json
  Champions League .... openfootball/champions-league       https://github.com/openfootball/champions-league
  Euro 2024 ........... openfootball/euro.json              https://github.com/openfootball/euro.json
  World Cup 2026 ...... openfootball/worldcup.json          https://github.com/openfootball/worldcup.json
  Ramadan / Eid ....... Diyanet calendar (see RELIGIOUS below for per-row verification)
  Game releases ....... Wikipedia infoboxes (see GAME_RELEASES below)
"""
from __future__ import annotations

import json
import re
import urllib.request
from datetime import timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "external"
LOCAL_TZ = "Europe/Istanbul"
UA = {"User-Agent": "DSA210-student-project (calendar builder)"}

F1_URL = "https://api.jolpi.ca/ergast/f1/{year}.json?limit=100"
LALIGA_URL = "https://raw.githubusercontent.com/openfootball/football.json/master/{season}/es.1.json"
UCL_URL = "https://raw.githubusercontent.com/openfootball/champions-league/master/{season}/cl.txt"
EURO_URL = "https://raw.githubusercontent.com/openfootball/euro.json/master/2024/euro.json"
WC_URL = "https://raw.githubusercontent.com/openfootball/worldcup.json/master/2026/worldcup.json"

SEASONS = ["2022-23", "2023-24", "2024-25", "2025-26", "2026-27"]
UCL_SEASONS = ["2022-23", "2023-24", "2024-25", "2025-26"]  # 2026-27 not published by openfootball yet
UCL_KNOCKOUT = re.compile(r"(?i)round of 16|quarter|semi|final|playoff")  # knockout play-offs onwards
_BARCA = re.compile(r"\bBarcelona\b")


class BARCA:  # FC Barcelona, but not "RCD Espanyol de Barcelona"
    @staticmethod
    def search(team: str) -> bool:
        return bool(_BARCA.search(team)) and "Espanyol" not in team

# --- verified by hand (see README SOURCES for what each check found) -------------------
# Ramadan = first day of fasting .. day before Eid al-Fitr. Eid al-Fitr = 3 days, Eid al-Adha = 4 days
# (Turkey's official holiday lengths).
RELIGIOUS = [
    # event,         start,        days, verification
    ("ramadan",      "2023-03-23", None, "Diyanet-method calculation (api.aladhan.com, calendarMethod=DIYANET); no published source found, end confirmed by Eid date"),
    ("eid_al_fitr",  "2023-04-21", 3,    "Diyanet 2023 official holidays https://vakithesaplama.diyanet.gov.tr/icerik.php?icerik=155 ; timeanddate.com/holidays/turkey/2023"),
    ("eid_al_adha",  "2023-06-28", 4,    "Diyanet 2023 official holidays https://vakithesaplama.diyanet.gov.tr/icerik.php?icerik=155 ; timeanddate.com/holidays/turkey/2023"),
    ("ramadan",      "2024-03-11", None, "timeanddate.com/holidays/turkey/2024 ; matches Diyanet-method calculation"),
    ("eid_al_fitr",  "2024-04-10", 3,    "timeanddate.com/holidays/turkey/2024 ; matches Diyanet-method calculation"),
    ("eid_al_adha",  "2024-06-16", 4,    "timeanddate.com/holidays/turkey/2024 ; matches Diyanet-method calculation"),
    ("ramadan",      "2025-03-01", None, "timeanddate.com/holidays/turkey/2025 ; matches Diyanet-method calculation"),
    ("eid_al_fitr",  "2025-03-30", 3,    "timeanddate.com/holidays/turkey/2025 ; matches Diyanet-method calculation"),
    ("eid_al_adha",  "2025-06-06", 4,    "timeanddate.com/holidays/turkey/2025 ; matches Diyanet-method calculation"),
    ("ramadan",      "2026-02-19", None, "Diyanet Hijri calendar (1 Ramazan 1447) https://namazvakitleri.diyanet.gov.tr/tr-TR/dini-gunler ; timeanddate.com/holidays/turkey/2026 (the Diyanet-method calculation gives 18 Feb; the published Diyanet date is used)"),
    ("eid_al_fitr",  "2026-03-20", 3,    "Diyanet Hijri calendar (1 Şevval 1447) ; timeanddate.com/holidays/turkey/2026"),
    ("eid_al_adha",  "2026-05-27", 4,    "Diyanet Hijri calendar (10 Zilhicce 1447) ; timeanddate.com/holidays/turkey/2026"),
]

GAME_RELEASES = [
    # game, worldwide release, series, source
    ("EA Sports FC 24", "2023-09-29", "ea_fc", "https://en.wikipedia.org/wiki/EA_Sports_FC_24"),
    ("EA Sports FC 25", "2024-09-27", "ea_fc", "https://en.wikipedia.org/wiki/EA_Sports_FC_25"),
    ("EA Sports FC 26", "2025-09-26", "ea_fc", "https://en.wikipedia.org/wiki/EA_Sports_FC_26"),
    ("EA Sports FC 27", "2026-09-25", "ea_fc", "https://en.wikipedia.org/wiki/EA_Sports_FC_27"),
    ("F1 23",           "2023-06-16", "ea_f1", "https://en.wikipedia.org/wiki/F1_23"),
    ("F1 24",           "2024-05-31", "ea_f1", "https://en.wikipedia.org/wiki/F1_24"),
    ("F1 25",           "2025-05-30", "ea_f1", "https://en.wikipedia.org/wiki/F1_25"),
    # no F1 26: https://en.wikipedia.org/wiki/F1_26 redirects to F1 25 (2026 season shipped as an F1 25 expansion)
]

# Self-reported (no public source): university-era breaks only (the first term began 19 Sep 2024).
UNIVERSITY_BREAKS = [
    ("winter_2025", "2025-01-01", "2025-02-28"),
    ("summer_2025", "2025-06-15", "2025-09-30"),
    ("winter_2026", "2026-01-01", "2026-02-28"),
    ("summer_2026", "2026-06-15", "2026-09-30"),
]


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def to_istanbul(date: str, time: str, tz: str) -> pd.Timestamp:
    """Local kick-off (date + HH:MM in zone `tz`, or a fixed 'UTC±H' offset) -> naive Istanbul time."""
    ts = pd.Timestamp(f"{date} {time}")
    if tz.startswith("UTC"):
        ts = ts.tz_localize("UTC") - timedelta(hours=int(tz[3:] or 0))
    else:
        ts = ts.tz_localize(tz)
    return ts.tz_convert(LOCAL_TZ).tz_localize(None)


# --- F1 --------------------------------------------------------------------------------
def f1_races() -> pd.DataFrame:
    rows = []
    for year in range(2022, 2027):
        races = json.loads(get(F1_URL.format(year=year)))["MRData"]["RaceTable"]["Races"]
        for r in races:
            utc = pd.Timestamp(f"{r['date']} {r.get('time', '12:00:00Z').rstrip('Z')}").tz_localize("UTC")
            rows.append({"event_type": "f1_race", "competition": "Formula 1", "stage": f"Round {r['round']}",
                         "name": r["raceName"], "start_utc": utc.tz_localize(None),
                         "start_istanbul": utc.tz_convert(LOCAL_TZ).tz_localize(None),
                         "time_known": "time" in r, "source": F1_URL.format(year=year)})
    return pd.DataFrame(rows)


# --- football --------------------------------------------------------------------------
def laliga_barca() -> list[dict]:
    rows = []
    for s in SEASONS:
        url = LALIGA_URL.format(season=s)
        for m in json.loads(get(url))["matches"]:
            if not (BARCA.search(m["team1"]) or BARCA.search(m["team2"])):
                continue
            rows.append(_match("barcelona", "La Liga", m.get("round", ""), m["date"], m.get("time"),
                               "Europe/Madrid", m["team1"], m["team2"], url))
    return rows


def _match(etype, comp, stage, date, time, tz, t1, t2, url) -> dict:
    known = bool(time)
    if time and " UTC" in time:  # worldcup.json gives e.g. "13:00 UTC-6"
        time, tz = time.split(" ")
    start = to_istanbul(date, time if known else "12:00", tz)
    return {"event_type": etype, "competition": comp, "stage": stage, "name": f"{t1} v {t2}",
            "start_local": f"{date} {time or ''}".strip(), "local_tz": tz,
            "start_istanbul": start, "time_known": known, "source": url}


def ucl_matches() -> list[dict]:
    """Parse openfootball's plain-text format: '▪ stage', date lines, '  HH:MM  A v B  score'."""
    rows = []
    months = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    for s in UCL_SEASONS:
        url = UCL_URL.format(season=s)
        y1, y2 = int(s[:4]), int(s[:4]) + 1
        stage, date, time = "", None, None
        for line in get(url).decode("utf-8").splitlines():
            if line.startswith("▪"):
                stage, time = line[1:].strip(), None
                continue
            d = re.match(rf"^\s+\w{{3}} ({months}) (\d{{1,2}})(?: (\d{{4}}))?\s*$", line)
            if d:
                mon = pd.Timestamp(f"1 {d[1]} 2000").month
                year = int(d[3]) if d[3] else (y1 if mon >= 7 else y2)
                date, time = f"{year}-{mon:02d}-{int(d[2]):02d}", None
                continue
            m = re.match(r"^\s+(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)\s{2,}", line)
            if m and date:
                time = m[1] or time
                t1, t2 = m[2].strip(), m[3].strip()
                ko = bool(UCL_KNOCKOUT.search(stage)) and not re.search(r"(?i)group|gruppe|league", stage)
                if ko:
                    rows.append(_match("ucl_knockout", "Champions League", stage, date, time, "Europe/Paris", t1, t2, url))
                if BARCA.search(t1) or BARCA.search(t2):
                    rows.append(_match("barcelona", "Champions League", stage, date, time, "Europe/Paris", t1, t2, url))
    return rows


def tournament(url: str, etype: str, comp: str, tz: str) -> list[dict]:
    return [_match(etype, comp, m.get("round", ""), m["date"], m.get("time"), tz, m["team1"], m["team2"], url)
            for m in json.loads(get(url))["matches"]]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    f1 = f1_races()
    f1.to_csv(OUT / "f1_races.csv", index=False)

    foot = pd.DataFrame(laliga_barca() + ucl_matches()
                        + tournament(EURO_URL, "euro2024", "UEFA Euro 2024", "Europe/Berlin")
                        + tournament(WC_URL, "worldcup2026", "FIFA World Cup 2026", "UTC"))
    foot = foot.sort_values("start_istanbul").drop_duplicates(["event_type", "name", "start_istanbul"])
    foot.to_csv(OUT / "football_matches.csv", index=False)

    rel = []
    for event, start, days, check in RELIGIOUS:
        s = pd.Timestamp(start)
        rel.append({"event": event, "start": s.date(), "end": None if days else None, "days": days, "verification": check})
    rel = pd.DataFrame(rel)
    # Ramadan ends the day before that year's Eid al-Fitr
    for i, r in rel[rel.event == "ramadan"].iterrows():
        eid = rel[(rel.event == "eid_al_fitr") & (pd.to_datetime(rel.start).dt.year == pd.Timestamp(r.start).year)].iloc[0]
        rel.loc[i, "end"] = (pd.Timestamp(eid.start) - timedelta(days=1)).date()
        rel.loc[i, "days"] = (pd.Timestamp(rel.loc[i, "end"]) - pd.Timestamp(r.start)).days + 1
    for i, r in rel[rel.event != "ramadan"].iterrows():
        rel.loc[i, "end"] = (pd.Timestamp(r.start) + timedelta(days=int(r.days) - 1)).date()
    rel["days"] = rel["days"].astype(int)
    rel.to_csv(OUT / "religious_calendar.csv", index=False)

    pd.DataFrame(GAME_RELEASES, columns=["game", "release_date", "series", "source"]).to_csv(
        OUT / "game_releases.csv", index=False)
    pd.DataFrame(UNIVERSITY_BREAKS, columns=["break", "start", "end"]).assign(
        source="self-reported (university-era only; first term began 2024-09-19)").to_csv(
        OUT / "university_breaks.csv", index=False)

    # --- summary printed for checking ---
    print(f"F1 races: {len(f1)} ({f1.start_istanbul.min():%Y-%m-%d} → {f1.start_istanbul.max():%Y-%m-%d}), "
          f"missing start time: {(~f1.time_known).sum()}")
    print(foot.groupby("event_type").agg(n=("name", "size"), first=("start_istanbul", "min"),
                                         last=("start_istanbul", "max"), no_time=("time_known", lambda s: (~s).sum())))
    print(rel[["event", "start", "end", "days"]].to_string(index=False))


if __name__ == "__main__":
    main()
