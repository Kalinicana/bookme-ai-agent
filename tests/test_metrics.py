from datetime import date
import unittest

from app.metrics import build_business_metrics
from app.repositories import InMemoryBookMeRepository


def sample_dataset():
    return InMemoryBookMeRepository(
        {
            "users": [
                {"id": "admin-1", "email": "admin@bookme.local", "role": "admin"},
                {"id": "owner-1", "email": "owner@bookme.local", "role": "owner"},
                {"id": "user-1", "email": "user@bookme.local", "role": "user"},
            ],
            "salons": [
                {
                    "id": "salon-1",
                    "name": "Luna Beauty",
                    "ownerId": "owner-1",
                    "ownerEmail": "owner@bookme.local",
                    "active": True,
                    "approved": True,
                },
                {
                    "id": "salon-2",
                    "name": "Pending Hair",
                    "ownerId": "owner-1",
                    "ownerEmail": "owner@bookme.local",
                    "active": True,
                    "approved": False,
                },
                {
                    "id": "salon-3",
                    "name": "No Services Spa",
                    "ownerId": "owner-2",
                    "ownerEmail": "other@bookme.local",
                    "active": True,
                    "approved": True,
                },
            ],
            "services": [
                {
                    "id": "service-1",
                    "salonId": "salon-1",
                    "name": "Makeup",
                    "priceRsd": 5000,
                    "status": "active",
                },
                {
                    "id": "service-2",
                    "salonId": "salon-2",
                    "name": "Cut",
                    "priceRsd": 3000,
                    "status": "inactive",
                },
            ],
            "bookings": [
                {
                    "id": "booking-1",
                    "salonId": "salon-1",
                    "salonName": "Luna Beauty",
                    "ownerId": "owner-1",
                    "serviceId": "service-1",
                    "serviceName": "Makeup",
                    "date": "2026-07-06",
                    "startsAt": "10:00",
                    "endsAt": "11:00",
                    "priceRsd": 5000,
                    "status": "confirmed",
                },
                {
                    "id": "booking-2",
                    "salonId": "salon-1",
                    "salonName": "Luna Beauty",
                    "ownerId": "owner-1",
                    "serviceId": "service-1",
                    "serviceName": "Makeup",
                    "date": "2026-07-06",
                    "startsAt": "10:00",
                    "endsAt": "11:00",
                    "priceRsd": 5000,
                    "status": "confirmed",
                },
                {
                    "id": "booking-3",
                    "salonId": "salon-1",
                    "salonName": "Luna Beauty",
                    "ownerId": "owner-1",
                    "serviceId": "service-1",
                    "serviceName": "Makeup",
                    "date": "2026-07-07",
                    "startsAt": "12:00",
                    "endsAt": "13:00",
                    "priceRsd": 5000,
                    "status": "cancelled",
                },
            ],
            "favorites": [
                {"id": "user-1_salon-1", "userId": "user-1", "salonId": "salon-1"}
            ],
        },
    ).load_dataset()


class MetricsTest(unittest.TestCase):
    def test_gross_revenue_uses_only_confirmed_bookings(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )

        self.assertEqual(metrics.summary["gross_revenue_rsd"], 10000)
        self.assertEqual(metrics.summary["confirmed_bookings"], 2)
        self.assertEqual(metrics.summary["cancelled_bookings"], 1)

    def test_cancellation_rate_is_calculated(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )

        self.assertEqual(metrics.summary["cancellation_rate_percent"], 33.33)

    def test_owner_report_filters_to_owner_salons(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="owner",
            owner_email="owner@bookme.local",
            period_days=30,
            today=date(2026, 7, 7),
        )

        self.assertEqual(metrics.summary["total_salons"], 2)
        self.assertEqual(metrics.summary["gross_revenue_rsd"], 10000)

    def test_admin_report_detects_pending_and_data_quality_risks(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )

        self.assertIn("Pending Hair", metrics.pending_approval_salons)
        self.assertIn("Pending Hair", metrics.salons_without_active_services)
        self.assertIn("No Services Spa", metrics.salons_without_active_services)

    def test_duplicate_confirmed_booking_is_detected(self):
        metrics = build_business_metrics(
            sample_dataset(),
            scope="admin",
            period_days=30,
            today=date(2026, 7, 7),
        )

        self.assertEqual(len(metrics.duplicate_booking_risks), 1)
        self.assertEqual(metrics.duplicate_booking_risks[0]["count"], 2)


if __name__ == "__main__":
    unittest.main()

