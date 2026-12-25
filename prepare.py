"""Build a weekly panel from the LFB historical workbook."""
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
import hashlib
import sqlite3
import sys

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
GROUPS = ("Fire", "False Alarm", "Special Service")
START, END = date(2018, 1, 1), date(2023, 12, 24)


def call_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d %b %Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised DateOfCall: {value!r}")


def build(path):
    OUT.mkdir(exist_ok=True)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    stats = Counter()
    days = Counter()
    seen = {}
    processed = []
    try:
        for ws in wb.worksheets:
            rows = ws.values
            header = [str(c).strip().casefold() for c in next(rows, ())]
            fields = ("incidentnumber", "dateofcall", "incidentgroup")
            if not all(k in header for k in fields):
                continue
            processed.append(ws.title)
            i, d, g = [header.index(k) for k in fields]
            for row in rows:
                if all(v is None for v in row):
                    continue
                stats["nonblank"] += 1
                day = call_date(row[d])
                if not START <= day <= END:
                    stats["outside_period"] += 1
                    continue
                key = str(row[i]).strip()
                group = str(row[g]).strip().title()
                if row[i] is None or not key or group not in GROUPS:
                    raise ValueError(f"Invalid incident ID or group in {ws.title}: {key}, {group}")
                item = (day, group)
                if key in seen:
                    if seen[key] != item:
                        raise ValueError(f"Conflicting date or group for incident {key}")
                    stats["duplicates"] += 1
                    continue
                seen[key] = item
                days[item] += 1
    finally:
        wb.close()
    calendar = {START + timedelta(days=n) for n in range((END-START).days+1)}
    missing = calendar - {d for d, g in days}
    if missing:
        raise ValueError(f"Coverage gap: {len(missing)} missing citywide dates. Check workbook.")
    with sqlite3.connect(OUT / "workload.sqlite") as db:
        with db:
            db.execute("DROP TABLE IF EXISTS daily")
            db.execute("CREATE TABLE daily(day TEXT, category TEXT, n INTEGER, PRIMARY KEY(day,category))")
            db.executemany("INSERT INTO daily VALUES(?,?,?)",
                           [(d.isoformat(), g, n) for (d, g), n in days.items()])
        weekly = pd.read_sql_query((ROOT / "weekly.sql").read_text(), db)
    assert len(weekly) == 312 * len(GROUPS) and weekly.n.sum() == len(seen)
    weekly.to_csv(OUT / "weekly.csv", index=False)
    print("Input SHA256", digest, "Sheets", processed, "Audit", dict(stats), "distinct IDs", len(seen))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
