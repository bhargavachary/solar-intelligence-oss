"""
Honest analytics for the dashboard, computed from recorded history.

Every number here comes from measured data in ``data/energy_history.csv`` and
today's hourly readings. Where a value cannot be measured with the available
telemetry (string voltage, long-term degradation), it is ``None`` rather than a
placeholder, and the dashboard shows "--".

Definitions
-----------
- Hourly columns ``hNN_kw`` hold the energy generated in that clock hour (kWh),
  which equals the average power over the hour in kW.
- ``peak_power_kw`` is the highest hourly average power of the day.
- A day with zero yield and no hourly readings is ``no_data`` (logger or
  inverter offline), not a measured zero.
- Capacity factor = energy / (capacity x 24 h) over days with data.
- Performance ratio (estimate) = energy / (capacity x reference peak-sun-hours),
  using the monthly reference irradiance for Berhampur in ``PSH_REFERENCE``.
"""

from __future__ import annotations

import statistics
from datetime import date, datetime, timedelta

HOUR_COLS = [f"h{h:02d}_kw" for h in range(5, 20)]

# Reference peak-sun-hours per month for Berhampur, Odisha (Jan..Dec).
# Used only for the estimated performance ratio and the seasonal forecast.
PSH_REFERENCE = [5.2, 5.8, 6.3, 6.8, 7.0, 5.5, 3.8, 3.5, 4.2, 5.1, 5.4, 5.0]

WINDOW_DAYS = 30


def _f(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def hourly_values(row: dict) -> list[float]:
    """Hourly average power values (kW) recorded for a CSV row; blanks skipped."""
    out = []
    for c in HOUR_COLS:
        v = row.get(c, "")
        if v not in ("", None):
            out.append(_f(v))
    return out


def classify_row(row: dict) -> dict:
    """Return a copy of a CSV row with peak, average and source made consistent."""
    r = dict(row)
    hours = hourly_values(r)
    y = _f(r.get("yield_kwh"))
    gen_hours = [h for h in hours if h > 0]
    if gen_hours:
        r["peak_power_kw"] = round(max(gen_hours), 3)
        r["avg_power_kw"] = round(y / len(gen_hours), 3) if y > 0 else round(statistics.mean(gen_hours), 3)
    else:
        # No hourly profile recorded: peak and average cannot be measured.
        r["peak_power_kw"] = ""
        r["avg_power_kw"] = ""
    if y <= 0 and not gen_hours:
        r["source"] = "no_data"
    elif r.get("source") in ("", None, "no_data"):
        r["source"] = "api"
    return r


def _daily(rows: list[dict]) -> dict[str, dict]:
    return {r["date"]: r for r in rows if r.get("date")}


def _window(rows_by_date: dict[str, dict], end: date, days: int) -> list[tuple[str, dict | None]]:
    return [((end - timedelta(d)).isoformat(), rows_by_date.get((end - timedelta(d)).isoformat()))
            for d in range(days - 1, -1, -1)]


def _grade(score: float) -> str:
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "E"


def _ewma(values: list[float], alpha: float = 0.4) -> list[float]:
    out, s = [], None
    for v in values:
        s = v if s is None else alpha * v + (1 - alpha) * s
        out.append(round(s, 3))
    return out


def enrich(dashboard: dict, csv_rows: list[dict], capacity_kw: float | None = None) -> dict:
    """Replace placeholder sections of a schema v5.0 payload with measured values."""
    meta = dashboard.setdefault("meta", {})
    cap = _f(capacity_kw or meta.get("plant_capacity_kw") or 2.32)
    rows = sorted((classify_row(r) for r in csv_rows if r.get("date")), key=lambda r: r["date"])
    by_date = _daily(rows)
    today_str = (meta.get("generated_at") or datetime.now().strftime("%Y-%m-%d")).split(" ")[0]
    today = date.fromisoformat(today_str)

    data_rows = [r for r in rows if r["source"] != "no_data"]
    meta["log_count"] = len(data_rows)
    if rows:
        meta["date_range"] = {"first": rows[0]["date"], "last": rows[-1]["date"]}
    meta.pop("plant_id", None)  # internal identifier; not needed by the dashboard

    # Last 7 calendar days (spans month boundaries)
    last7 = []
    for d, r in _window(by_date, today, 7):
        if not r:
            continue
        hrs = hourly_values(r)
        last7.append({
            "date": d,
            "yield_kwh": round(_f(r.get("yield_kwh")), 2),
            "peak_power_kw": _f(r["peak_power_kw"]) if r["peak_power_kw"] != "" else None,
            "avg_power_kw": _f(r["avg_power_kw"]) if r["avg_power_kw"] != "" else None,
            "record_count": len(hrs),
            "source": r["source"],
        })
    dashboard["last_7_days"] = last7

    # Monthly totals across the whole history
    monthly: dict[str, dict] = {}
    for r in rows:
        dt = date.fromisoformat(r["date"])
        key = f"{dt.strftime('%B').lower()}_{dt.year}"
        m = monthly.setdefault(key, {"yield_kwh": 0.0, "days_active": 0, "days_no_data": 0, "peak_power_kw": None})
        y = _f(r.get("yield_kwh"))
        m["yield_kwh"] = round(m["yield_kwh"] + y, 2)
        if r["source"] == "no_data":
            m["days_no_data"] += 1
        elif y > 0:
            m["days_active"] += 1
        if r["peak_power_kw"] != "":
            pk = _f(r["peak_power_kw"])
            m["peak_power_kw"] = pk if m["peak_power_kw"] is None else max(m["peak_power_kw"], pk)
    dashboard["monthly"] = monthly

    # Rolling window metrics
    win = _window(by_date, today, WINDOW_DAYS)
    present = [(d, r) for d, r in win if r is not None]
    with_data = [(d, r) for d, r in present if r["source"] != "no_data"]
    generating = [(d, r) for d, r in with_data if _f(r.get("yield_kwh")) > 0]
    yields = [_f(r["yield_kwh"]) for _, r in generating]
    energy = sum(yields)

    cf = round(energy / (cap * 24 * len(with_data)) * 100, 1) if with_data and cap else None
    ref = sum(cap * PSH_REFERENCE[date.fromisoformat(d).month - 1] for d, _ in generating)
    pr = round(energy / ref * 100, 1) if ref else None
    uptime = round(len(generating) / WINDOW_DAYS * 100, 1)
    dq = round(len(with_data) / WINDOW_DAYS * 100, 1)
    if len(yields) > 1 and statistics.mean(yields) > 0:
        consistency = round(max(0.0, 100 - statistics.pstdev(yields) / statistics.mean(yields) * 100), 1)
    else:
        consistency = None

    factors = {"performance_ratio": pr, "capacity_factor": cf, "consistency": consistency, "data_quality": dq}
    parts = [min(pr, 100) if pr is not None else None, uptime, dq, consistency]
    parts = [p for p in parts if p is not None]
    score = round(statistics.mean(parts), 1) if parts else 0

    # Today's hourly profile
    today_hours = [_f(rec.get("current_power_kw")) for rec in dashboard.get("today_records", [])]
    gen_today = [h for h in today_hours if h > 0]
    live = dashboard.get("live", {})
    daily_today = _f(live.get("daily_yield_kwh"))

    same_month = [_f(r["yield_kwh"]) for r in data_rows
                  if r["date"][5:7] == today_str[5:7] and r["date"] != today_str and _f(r["yield_kwh"]) > 0]
    expected = round(statistics.mean(same_month), 2) if same_month else (round(statistics.mean(yields), 2) if yields else None)

    alerts = []
    last_data = max((r["date"] for r in data_rows), default=None)
    if last_data and (today - date.fromisoformat(last_data)).days >= 2:
        alerts.append({"level": "warning", "message": f"No telemetry since {last_data}."})
    if expected and daily_today and live.get("timestamp", "")[11:13] >= "17" and daily_today < 0.5 * expected:
        alerts.append({"level": "info", "message": f"Today's yield is under half the usual {expected} kWh for this month."})

    stats_power = None
    if gen_today:
        q = statistics.quantiles(gen_today, n=4) if len(gen_today) > 1 else [gen_today[0]] * 3
        stats_power = {
            "mean": round(statistics.mean(gen_today), 3), "median": round(statistics.median(gen_today), 3),
            "std": round(statistics.pstdev(gen_today), 3), "q25": round(q[0], 3), "q75": round(q[2], 3),
            "min": round(min(gen_today), 3), "max": round(max(gen_today), 3),
        }
    ew = _ewma(gen_today)
    direction = "stable"
    if len(ew) >= 2:
        direction = "rising" if ew[-1] > ew[-2] * 1.05 else "falling" if ew[-1] < ew[-2] * 0.95 else "stable"

    monthly_forecast = [round(cap * psh * 30 * 0.75, 1) for psh in PSH_REFERENCE]
    analytics = dashboard.setdefault("analytics", {})
    analytics.update({
        "health": {
            "overall_score": score, "grade": _grade(score), "uptime_pct": uptime,
            "degradation_pct": None,  # needs more than a year of data
            "factors": factors, "window_days": WINDOW_DAYS,
        },
        "capacity_factor_pct": cf,
        "performance_ratio_pct": pr,
        "statistics": {
            "power": stats_power or {k: None for k in ("mean", "median", "std", "q25", "q75", "min", "max")},
            "voltage": {"mean": None, "std": None},  # not reported by this inverter's cloud API
            "daily_yield": {"max_observed": round(max((_f(r["yield_kwh"]) for r in data_rows), default=0), 2),
                            "expected_today": expected},
        },
        "daily_progress": [{"date": d, "yield_kwh": round(_f(r["yield_kwh"]), 2)} for d, r in with_data],
        "power_trend": {"ewma": ew, "trend_direction": direction},
        "production_monitoring": {
            "alerts": alerts, "avg_daily_yield_kwh": round(statistics.mean(yields), 2) if yields else None,
            "peak_power_kw": round(max(gen_today), 3) if gen_today else None, "consistency_score": consistency,
        },
        "anomalies": {"total_count": len(present) - len(with_data), "no_data_days": [d for d, r in present if r["source"] == "no_data"]},
        "seasonal_forecast": {
            "annual_kwh": round(sum(monthly_forecast), 1), "monthly_kwh": monthly_forecast,
            "month_names": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            "current_month_kwh": monthly_forecast[today.month - 1], "basis": "reference peak-sun-hours x 0.75",
        },
    })

    summary = dashboard.setdefault("summary", {})
    summary["peak_power_kw"] = round(max(gen_today), 3) if gen_today else None
    summary["avg_power_kw"] = round(daily_today / len(gen_today), 3) if gen_today and daily_today else None
    summary["data_quality_score"] = dq
    summary["uptime_pct"] = uptime
    for rec in dashboard.get("today_records", []):
        rec.pop("plant_id", None)
    return dashboard
