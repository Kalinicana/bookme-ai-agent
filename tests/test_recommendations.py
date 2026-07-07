from datetime import date
import unittest

from app.agent import build_rule_based_report
from app.metrics import build_business_metrics
from tests.test_metrics import sample_dataset


class RecommendationTest(unittest.TestCase):
    def test_rule_based_report_contains_duplicate_booking_risk(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )
        report = build_rule_based_report(metrics)

        self.assertTrue(
            any(risk.priority == "P0" and risk.area == "booking" for risk in report.risks),
        )
        self.assertTrue(
            any(
                recommendation.priority == "P0"
                and recommendation.area == "risk"
                for recommendation in report.recommendations
            ),
        )

    def test_rule_based_report_contains_pending_approval_recommendation(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )
        report = build_rule_based_report(metrics)

        self.assertTrue(
            any(
                "pending" in recommendation.recommendation.lower()
                for recommendation in report.recommendations
            ),
        )


if __name__ == "__main__":
    unittest.main()

