"""Point-in-time monthly port nowcasts, with a common calendar holdout."""
from calendar import monthrange
from datetime import date, timedelta
import csv
import math
from pathlib import Path

import numpy as np
import pandas as pd


def read_port(path):
    with Path(path).open() as f:
        rows = sorted(csv.DictReader(f), key=lambda r: r["month"])
    previous = None
    for row in rows:
        period = pd.Period(row["month"], freq="M")
        if row["month"] != str(period) or row["month"] == previous:
            raise ValueError("Expected distinct YYYY-MM benchmark periods")
        if date.fromisoformat(row["released_on"]) <= period.end_time.date():
            raise ValueError("Publication must follow the observation month")
        if not row["source_url"].startswith("https://"):
            raise ValueError("Each reading needs a dated public source")
        value = float(row["loaded_import_teu"])
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Expected positive full import TEU")
        row["loaded_import_teu"] = value
        previous = row["month"]
    return rows


def read_availability(path):
    if not path:
        return {}
    dates = {}
    with Path(path).open() as f:
        for row in csv.DictReader(f):
            week = date.fromisoformat(row["week"])
            known = date.fromisoformat(row["available_on"])
            if week.weekday() or known < week + timedelta(days=6) or not row["source"].strip() or week in dates:
                raise ValueError("Check weekly availability date, unique Monday and supporting source")
            dates[week] = known
    return dates


def forecast_date(period):
    last = date(period.year, period.month, monthrange(period.year, period.month)[1])
    day = last - timedelta(days=1)
    return day - timedelta(days=(day.weekday() - 1) % 7)


def port_pairs(port):
    """Schedule from the target calendar and previously documented releases."""
    by_month = {r["month"]: r for r in port}
    for target in port:
        period = pd.Period(target["month"], freq="M")
        origin = forecast_date(period)
        prior = by_month.get(str(period - 1))
        if prior and date.fromisoformat(prior["released_on"]) <= origin:
            yield period, origin, prior, target


def observations(weeks, port, availability):
    weekly = {date.fromisoformat(w["week"]): w for w in weeks}
    pairs = []
    for period, origin, prior, target in port_pairs(port):
        start = origin - timedelta(days=8)
        w = weekly.get(start)
        if not w or not w["eligible"] or availability.get(start, date.max) > origin:
            continue
        pairs.append(dict(month=str(period), origin=origin.isoformat(), week=start.isoformat(),
                          week_available_on=availability[start].isoformat(), prior_month=prior["month"],
                          prior_released_on=prior["released_on"], prior=prior["loaded_import_teu"],
                          count=w["count"], weight=w["weight"], actual=target["loaded_import_teu"],
                          released_on=target["released_on"]))
    return pairs


def correction(train, new, columns):
    x = np.array([[r[k] for k in columns] for r in train], dtype=float)
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale == 0] = 1
    residual = np.array([r["actual"] - r["prior"] for r in train])
    coef = np.linalg.lstsq((x - center) / scale, residual, rcond=None)[0]
    return float(new["prior"] + ((np.array([new[k] for k in columns]) - center) / scale) @ coef)


def backtest(weeks, port, availability, lanes_confirmed, holdout):
    months = [str(m) for m in pd.period_range(holdout, periods=12, freq="M")]
    result = dict(period=[months[0], months[-1]], scores=[], predictions=[], usable_months=0)
    first_origin = forecast_date(pd.Period(months[0], freq="M")).isoformat()
    scheduled = list(port_pairs(port))
    result["port_only"] = {
        "earlier_known_outcomes": sum(target["released_on"] <= first_origin for _, _, _, target in scheduled),
        "eligible_holdout_months": [str(period) for period, _, _, _ in scheduled if str(period) in months],
    }
    if not weeks:
        result["note"] = "Waiting for the station export. All three forecasts will be scored on the same held-out months."
        available = len(result["port_only"]["eligible_holdout_months"])
        if available < 9:
            result["note"] += (f" Dated port releases currently qualify for {available} of 12 test months. "
                               f"The test needs {9 - available} additional on-time port {'reading' if 9 - available == 1 else 'readings'}.")
        return result
    if not availability or not lanes_confirmed:
        result["note"] = "Weekly records are available. The test needs a confirmed lane inventory and dated evidence of when each week’s measurements were available."
        return result
    pairs = observations(weeks, port, availability)
    result["usable_months"] = len(pairs)
    by_month = {r["month"]: r for r in pairs}
    missing = [m for m in months if m not in by_month]
    n_train = sum(r["released_on"] <= first_origin for r in pairs)
    result["missing_holdout_months"] = missing
    if len(missing) > 3 or n_train < 24:
        result["note"] = (f"{n_train} of 24 required training months and {12-len(missing)} of 12 scheduled holdout months (9 required) "
                          "have comparable, dated inputs. Extend the overlapping station and port records before scoring.")
        return result
    for month in months:
        if month not in by_month:
            continue
        row = by_month[month]
        train = [r for r in pairs if r["released_on"] <= row["origin"] and r["month"] < month]
        result["predictions"].append(dict(**row, training_months=len(train), persistence=row["prior"],
            counts=correction(train, row, ["count"]), weights=correction(train, row, ["count", "weight"])))
    for key in ("persistence", "counts", "weights"):
        errors = np.array([r[key] - r["actual"] for r in result["predictions"]])
        result["scores"].append({"model": key, "mae": abs(errors).mean(), "rmse": np.sqrt((errors**2).mean())})
    counts, weights = [r["mae"] for r in result["scores"][1:]]
    if abs(counts - weights) < 0.000001:
        result["note"] = "Adding weight left average absolute error unchanged on the held-out months."
    else:
        change = "reduced" if weights < counts else "increased"
        result["note"] = f"Adding weight {change} average absolute error by {abs(counts-weights):,.1f} TEU versus counts alone on the held-out months."
    return result
