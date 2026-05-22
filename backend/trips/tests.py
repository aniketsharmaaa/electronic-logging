from datetime import date

from django.test import SimpleTestCase

from .hos_engine import plan_hos_logs


class HOSEngineTests(SimpleTestCase):
    def test_generated_days_sum_to_24_hours(self):
        logs = plan_hos_logs(
            total_miles=857,
            pickup_miles=297,
            pickup_location="St. Louis, MO",
            dropoff_location="Dallas, TX",
            start_location="Chicago, IL",
            current_cycle_used=22.5,
            start_date=date(2026, 5, 18),
        )

        self.assertGreaterEqual(len(logs), 1)
        for day in logs:
            self.assertAlmostEqual(sum(day["totals"].values()), 24.0, places=2)
            self.assertEqual(day["segments"][0]["start_hour"], 0.0)
            self.assertEqual(day["segments"][-1]["end_hour"], 24.0)

    def test_restart_when_cycle_is_exhausted(self):
        logs = plan_hos_logs(
            total_miles=700,
            pickup_miles=100,
            pickup_location="Pickup",
            dropoff_location="Dropoff",
            start_location="Start",
            current_cycle_used=69.9,
            start_date=date(2026, 5, 18),
        )

        remarks = " ".join(remark for day in logs for remark in day["remarks"])
        self.assertIn("34-hour restart", remarks)
