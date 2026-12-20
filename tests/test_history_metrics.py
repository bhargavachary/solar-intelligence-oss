"""Tests for history_metrics: measured analytics, no placeholders."""
import unittest

from history_metrics import classify_row, enrich, HOUR_COLS


def row(date, y, hours=None, source="api"):
    r = {"date": date, "yield_kwh": str(y), "peak_power_kw": "1.508", "avg_power_kw": "", "source": source}
    for c in HOUR_COLS:
        r[c] = ""
    for i, v in enumerate(hours or []):
        r[HOUR_COLS[i + 2]] = str(v)
    return r


class TestClassifyRow(unittest.TestCase):
    def test_peak_comes_from_hourly_profile(self):
        r = classify_row(row("2026-11-01", 6.0, [0.2, 0.8, 1.6, 1.4, 0.9]))
        self.assertEqual(r["peak_power_kw"], 1.6)
        self.assertAlmostEqual(r["avg_power_kw"], 1.2, places=3)

    def test_zero_day_without_hourly_is_no_data(self):
        r = classify_row(row("2026-05-01", 0))
        self.assertEqual(r["source"], "no_data")
        self.assertEqual(r["peak_power_kw"], "")

    def test_yield_without_hourly_has_no_fabricated_peak(self):
        r = classify_row(row("2026-02-14", 9.4))
        self.assertEqual(r["source"], "api")
        self.assertEqual(r["peak_power_kw"], "")


class TestEnrich(unittest.TestCase):
    def setUp(self):
        self.rows = [row(f"2026-10-{d:02d}", 8.0, [0.3, 1.0, 1.5, 1.2, 0.8]) for d in range(1, 31)]
        self.rows[4] = row("2026-10-05", 0)  # outage
        self.rows.append(row("2026-11-01", 7.0, [0.2, 0.9, 1.4]))
        self.dash = {
            "meta": {"generated_at": "2026-11-01 19:00:00", "plant_capacity_kw": 2.32, "plant_id": "secret"},
            "live": {"daily_yield_kwh": 7.0, "timestamp": "2026-11-01 18:00:00"},
            "today_records": [{"current_power_kw": v, "plant_id": "secret"} for v in (0.2, 0.9, 1.4)],
            "analytics": {"health": {"overall_score": 92.0, "grade": "A+"}},
        }
        enrich(self.dash, self.rows)

    def test_monthly_covers_whole_history(self):
        self.assertIn("october_2026", self.dash["monthly"])
        self.assertIn("november_2026", self.dash["monthly"])
        self.assertEqual(self.dash["monthly"]["october_2026"]["days_no_data"], 1)

    def test_no_placeholder_values(self):
        h = self.dash["analytics"]["health"]
        self.assertNotEqual((h["overall_score"], h["grade"]), (92.0, "A+"))
        self.assertIsNone(h["degradation_pct"])
        self.assertIsNone(self.dash["analytics"]["statistics"]["voltage"]["mean"])

    def test_capacity_factor_is_energy_based(self):
        cf = self.dash["analytics"]["capacity_factor_pct"]
        self.assertTrue(10 < cf < 20, cf)

    def test_plant_id_not_published(self):
        self.assertNotIn("plant_id", self.dash["meta"])
        self.assertNotIn("plant_id", self.dash["today_records"][0])

    def test_last_7_days_span_months(self):
        dates = [d["date"] for d in self.dash["last_7_days"]]
        self.assertEqual(dates[0][:7], "2026-10")
        self.assertEqual(dates[-1], "2026-11-01")


if __name__ == "__main__":
    unittest.main()
