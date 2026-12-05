"""Stream vehicle passages or disjoint hourly cells into local calendar weeks."""
from collections import Counter, defaultdict
from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile

import numpy as np
import pandas as pd

TZ = "America/Los_Angeles"
MONDAY = pd.Timedelta(days=7)
STATIONS = {"1": "Lodi", "27": "Tracy"}
REQUIRED = {"timestamp", "station_id", "direction", "lane", "vehicle_class", "gross_weight"}


def local_times(series):
    """Naive civil times need offsets during the repeated autumn hour."""
    has_offset = series.str.contains(r"(?:Z|[+-]\d{2}:?\d{2})$", regex=True)
    result = pd.Series(index=series.index, dtype=f"datetime64[ns, {TZ}]")
    if has_offset.any():
        result.loc[has_offset] = pd.to_datetime(series[has_offset], format="mixed", utc=True).dt.tz_convert(TZ)
    if (~has_offset).any():
        naive = pd.to_datetime(series[~has_offset], format="mixed", errors="raise")
        result.loc[~has_offset] = naive.dt.tz_localize(TZ, ambiguous="raise", nonexistent="raise")
    if result.isna().any():
        raise ValueError("Missing timestamp")
    return result


def integers(series, field):
    numbers = pd.to_numeric(series, errors="raise")
    if (numbers.isna() | ~np.isfinite(numbers) | numbers.lt(0) | numbers.mod(1).ne(0)).any():
        raise ValueError(f"{field} must contain nonnegative integers")
    return numbers.astype("int64")


def empty_week():
    return {"count": 0, "weighed": 0, "mass": 0., "hours": defaultdict(set),
            "class": defaultdict(lambda: [0, 0.]), "direction": defaultdict(lambda: [0, 0.])}


def read_wim(files, station, unit, rename, expected_lanes):
    if unit not in ("lb", "kg"):
        raise ValueError("Confirm weight units with --unit lb or kg")
    if len(set(Path(f).resolve() for f in files)) != len(files):
        raise ValueError("Repeated input file")
    weeks, audit = defaultdict(empty_week), Counter()
    with tempfile.TemporaryDirectory() as tmp, closing(sqlite3.connect(Path(tmp) / "keys.db")) as db:
        db.execute("CREATE TABLE ids (key TEXT PRIMARY KEY) WITHOUT ROWID")
        mode = None
        for file in files:
            with pd.read_csv(file, dtype=str, keep_default_na=False, chunksize=100_000) as chunks:
                for raw in chunks:
                    frame = raw.rename(columns=rename)
                    if not REQUIRED.issubset(frame) or frame.columns.duplicated().any():
                        raise ValueError(f"Check column mapping. Required: {sorted(REQUIRED)}")
                    frame = frame[frame.station_id.str.strip().str.lstrip("0") == station].copy()
                    audit["station_rows"] += len(frame)
                    if frame.empty:
                        continue
                    aggregate = "truck_count" in frame
                    if aggregate != ("weighed_count" in frame):
                        raise ValueError("Hourly inputs need both truck_count and weighed_count")
                    form = (aggregate, "record_id" in frame)
                    if mode is not None and mode != form:
                        raise ValueError("Use one consistent record layout for all input files")
                    mode = form
                    time = local_times(frame.timestamp)
                    civil = time.dt.tz_localize(None)
                    frame["week"] = (civil.dt.normalize() - pd.to_timedelta(civil.dt.weekday, unit="D")).dt.date
                    frame["hour"] = time.dt.tz_convert("UTC").dt.floor("h")
                    frame["direction"] = frame.direction.str.upper().str.strip().replace({"NB": "N", "SB": "S"})
                    if (~frame.direction.isin(["N", "S"]) | frame.lane.str.strip().eq("")).any():
                        raise ValueError("Confirm N/S direction and lane identifiers")
                    frame["channel"] = frame.direction + ":" + frame.lane.str.strip()
                    if expected_lanes and not set(frame.channel).issubset(expected_lanes):
                        raise ValueError("Input includes a lane outside the supplied inventory")
                    frame["vehicle_class"] = integers(frame.vehicle_class, "vehicle_class")
                    if aggregate:
                        if (time != frame.hour).any():
                            raise ValueError("Aggregate timestamps must mark the start of an hour")
                        ids = frame.hour.astype(str) + "|" + frame.channel + "|" + frame.vehicle_class.astype(str)
                    elif "record_id" in frame:
                        ids = frame.record_id.str.strip()
                        if ids.eq("").any():
                            raise ValueError("Empty passage ID")
                    else:
                        ids = None
                        audit["passages_without_ids"] += len(frame)
                    if ids is not None:
                        try:
                            db.executemany("INSERT INTO ids VALUES (?)", ((s,) for s in ids))
                        except sqlite3.IntegrityError as err:
                            raise ValueError("Repeated passage ID or overlapping hourly cell") from err
                    for (week, channel), hours in frame.groupby(["week", "channel"]).hour:
                        weeks[week]["hours"][channel].update(hours.unique())
                    trucks = frame[frame.vehicle_class.between(5, 13)].copy()
                    audit["excluded_class_rows"] += len(frame) - len(trucks)
                    if trucks.empty:
                        continue
                    weight = pd.to_numeric(trucks.gross_weight, errors="coerce") * (2.20462262185 if unit == "kg" else 1)
                    valid = np.isfinite(weight) & weight.gt(0)
                    trucks["count"] = integers(trucks.truck_count, "truck_count") if aggregate else 1
                    weighed = integers(trucks.weighed_count, "weighed_count") if aggregate else valid.astype(int)
                    if aggregate and ((weighed > trucks["count"]) | (weighed.gt(0) & ~valid)).any():
                        raise ValueError("Hourly weight denominator or reported mean is inconsistent")
                    trucks["weighed"] = weighed
                    trucks["mass"] = weight.where(valid, 0) * weighed
                    fields = ["count", "weighed", "mass"]
                    for (week, cls, direction), row in trucks.groupby(["week", "vehicle_class", "direction"])[fields].sum().iterrows():
                        record = weeks[week]
                        for field in fields:
                            record[field] += int(row[field]) if field != "mass" else float(row[field])
                        for name, key in [("class", str(cls)), ("direction", direction)]:
                            group = record[name][key]
                            group[0] += int(row.weighed)
                            group[1] += float(row.mass)
    if not weeks:
        raise ValueError(f"No records for selected station {station}")
    return summarize(weeks, expected_lanes), dict(audit)


def summarize(weeks, expected):
    result = []
    for monday in pd.date_range(min(weeks), max(weeks), freq="7D"):
        week = weeks.get(monday.date())
        base = {"week": monday.date().isoformat(), "count": None, "weight": None, "eligible": False,
                "coverage": None, "valid_fraction": None, "groups": {}, "lanes": [], "weighed": 0}
        if week:
            start = monday.tz_localize(TZ)
            end = (monday + MONDAY).tz_localize(TZ)
            hours = int((end - start) / pd.Timedelta(hours=1))
            lanes = sorted(expected or week["hours"])
            shares = [len(week["hours"][lane]) / hours for lane in lanes]
            days = [{h.tz_convert(TZ).date() for h in week["hours"][lane]} for lane in lanes]
            n, weighed = week["count"], week["weighed"]
            fraction = weighed / n if n else 0
            base.update(count=n, weighed=weighed, weight=week["mass"] / weighed if weighed else None,
                        valid_fraction=fraction, coverage=min(shares), lanes=lanes,
                        eligible=(all(len(d) == 7 for d in days) and min(shares) >= .95 and fraction >= .95),
                        groups={k: dict(week[k]) for k in ("class", "direction")})
        result.append(base)
    return result


def mix_shift(before, after, dimension):
    """Change after holding prior week's weighed-truck shares fixed."""
    prev, now = before["groups"][dimension], after["groups"][dimension]
    if any(k not in now or not now[k][0] for k, (n, _) in prev.items() if n):
        return None
    fixed = sum(n * now[k][1] / now[k][0] for k, (n, _) in prev.items() if n) / before["weighed"]
    return fixed - before["weight"]


def highlight(weeks):
    candidates = []
    for a, b in zip(weeks, weeks[1:]):
        if not (a["eligible"] and b["eligible"] and a["lanes"] == b["lanes"]):
            continue
        dc, dw = b["count"] / a["count"] - 1, b["weight"] / a["weight"] - 1
        if dc * dw < 0:
            candidates.append((abs(dc) + abs(dw), a, b, dc, dw))
    if not candidates:
        return None
    _, a, b, dc, dw = max(candidates, key=lambda v: v[0])
    return {"week": b["week"], "prior_week": a["week"], "count_change": dc, "weight_change": dw,
            "weight_delta": b["weight"] - a["weight"], "class_adjusted_lb": mix_shift(a, b, "class"),
            "direction_adjusted_lb": mix_shift(a, b, "direction"),
            "coverage": [a["coverage"], b["coverage"]], "valid": [a["valid_fraction"], b["valid_fraction"]]}
