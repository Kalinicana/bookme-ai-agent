"""Deterministic BookMe business metrics."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Iterable

from .errors import NotFoundError
from .schemas import (
    BookMeDataset,
    Booking,
    BusinessMetrics,
    ChartRow,
    Salon,
    Service,
)


def build_business_metrics(
    dataset: BookMeDataset,
    scope: str,
    period_days: int,
    owner_email: str | None = None,
    today: date | None = None,
) -> BusinessMetrics:
    """Build deterministic metrics before any LLM call."""

    today = today or date.today()
    cutoff = today - timedelta(days=period_days)
    limitations: list[str] = []

    if scope not in {"admin", "owner"}:
        raise ValueError("scope must be admin or owner")

    users = dataset.users
    salons = dataset.salons
    services = dataset.services
    bookings = _bookings_in_period(dataset.bookings, cutoff)
    favorites = dataset.favorites

    if scope == "owner":
        if not owner_email:
            raise NotFoundError("Owner email is required for owner reports.")

        owner_email_normalized = owner_email.strip().lower()
        owner_ids = {
            user.id
            for user in users
            if user.role == "owner" and user.email.strip().lower() == owner_email_normalized
        }
        salons = [
            salon
            for salon in salons
            if salon.ownerEmail.strip().lower() == owner_email_normalized
            or salon.ownerId in owner_ids
        ]
        if not salons:
            raise NotFoundError(f"No salons found for owner '{owner_email}'.")

        salon_ids = {salon.id for salon in salons}
        services = [service for service in services if service.salonId in salon_ids]
        bookings = [booking for booking in bookings if booking.salonId in salon_ids]
        favorites = [favorite for favorite in favorites if favorite.salonId in salon_ids]

    confirmed_bookings = [booking for booking in bookings if booking.status == "confirmed"]
    cancelled_bookings = [booking for booking in bookings if booking.status == "cancelled"]
    gross_revenue = sum(booking.priceRsd for booking in confirmed_bookings)
    total_bookings = len(confirmed_bookings) + len(cancelled_bookings)
    cancellation_rate = (
        round((len(cancelled_bookings) / total_bookings) * 100, 2)
        if total_bookings
        else 0
    )

    if not bookings:
        limitations.append("No bookings were found for the selected period.")

    if not services:
        limitations.append("No services were found for the selected scope.")

    users_by_role = Counter(user.role for user in users)
    active_services = [service for service in services if service.status == "active"]

    summary = {
        "total_users": len(users),
        "total_salons": len(salons),
        "active_salons": sum(1 for salon in salons if salon.active),
        "inactive_salons": sum(1 for salon in salons if not salon.active),
        "approved_salons": sum(1 for salon in salons if salon.approved),
        "pending_salons": sum(1 for salon in salons if not salon.approved),
        "total_services": len(services),
        "active_services": len(active_services),
        "confirmed_bookings": len(confirmed_bookings),
        "cancelled_bookings": len(cancelled_bookings),
        "gross_revenue_rsd": gross_revenue,
        "average_booking_value_rsd": (
            round(gross_revenue / len(confirmed_bookings))
            if confirmed_bookings
            else 0
        ),
        "cancellation_rate_percent": cancellation_rate,
        "favorites_count": len(favorites),
    }

    return BusinessMetrics(
        scope=scope,  # type: ignore[arg-type]
        generated_at=datetime.now().isoformat(timespec="seconds"),
        period_days=period_days,
        owner_email=owner_email,
        summary=summary,
        users_by_role=dict(users_by_role),
        revenue_by_salon=_revenue_by_salon(confirmed_bookings, salons),
        bookings_by_salon=_bookings_by_salon(confirmed_bookings, salons),
        bookings_by_service=_bookings_by_service(confirmed_bookings, services),
        popular_days=_popular_days(confirmed_bookings),
        popular_slots=_popular_slots(confirmed_bookings),
        salons_without_bookings=_salons_without_bookings(salons, confirmed_bookings),
        salons_without_active_services=_salons_without_active_services(
            salons,
            active_services,
        ),
        services_without_bookings=_services_without_bookings(
            services,
            confirmed_bookings,
            salons,
        ),
        pending_approval_salons=[
            salon.name or salon.id for salon in salons if not salon.approved
        ],
        duplicate_booking_risks=_duplicate_confirmed_booking_risks(
            confirmed_bookings,
        ),
        limitations=limitations,
    )


def _bookings_in_period(bookings: Iterable[Booking], cutoff: date) -> list[Booking]:
    result = []
    for booking in bookings:
        booking_date = _parse_date(booking.date)
        if booking_date is None or booking_date >= cutoff:
            result.append(booking)
    return result


def _parse_date(raw_date: str) -> date | None:
    if not raw_date:
        return None
    try:
        return date.fromisoformat(raw_date[:10])
    except ValueError:
        return None


def _revenue_by_salon(bookings: list[Booking], salons: list[Salon]) -> list[ChartRow]:
    names = {salon.id: salon.name or salon.id for salon in salons}
    revenue = defaultdict(int)
    for booking in bookings:
        revenue[booking.salonId] += booking.priceRsd
    return _to_chart_rows(revenue, names)


def _bookings_by_salon(bookings: list[Booking], salons: list[Salon]) -> list[ChartRow]:
    names = {salon.id: salon.name or salon.id for salon in salons}
    counts = Counter(booking.salonId for booking in bookings)
    return _to_chart_rows(counts, names)


def _bookings_by_service(
    bookings: list[Booking],
    services: list[Service],
) -> list[ChartRow]:
    names = {service.id: service.name or service.id for service in services}
    counts = Counter(booking.serviceId for booking in bookings)
    return _to_chart_rows(counts, names)


def _popular_days(bookings: list[Booking]) -> list[ChartRow]:
    counts = Counter(booking.date for booking in bookings if booking.date)
    return _to_chart_rows(counts, {})


def _popular_slots(bookings: list[Booking]) -> list[ChartRow]:
    counts = Counter(booking.startsAt for booking in bookings if booking.startsAt)
    return _to_chart_rows(counts, {})


def _salons_without_bookings(
    salons: list[Salon],
    bookings: list[Booking],
) -> list[str]:
    salon_ids_with_bookings = {booking.salonId for booking in bookings}
    return [
        salon.name or salon.id
        for salon in salons
        if salon.id not in salon_ids_with_bookings
    ]


def _salons_without_active_services(
    salons: list[Salon],
    active_services: list[Service],
) -> list[str]:
    salon_ids_with_active_services = {service.salonId for service in active_services}
    return [
        salon.name or salon.id
        for salon in salons
        if salon.id not in salon_ids_with_active_services
    ]


def _services_without_bookings(
    services: list[Service],
    bookings: list[Booking],
    salons: list[Salon],
) -> list[str]:
    service_ids_with_bookings = {booking.serviceId for booking in bookings}
    salon_names = {salon.id: salon.name or salon.id for salon in salons}
    return [
        f"{service.name or service.id} ({salon_names.get(service.salonId, service.salonId)})"
        for service in services
        if service.id not in service_ids_with_bookings
    ]


def _duplicate_confirmed_booking_risks(
    bookings: list[Booking],
) -> list[dict[str, object]]:
    groups: dict[tuple[str, str, str], list[Booking]] = defaultdict(list)
    for booking in bookings:
        groups[(booking.salonId, booking.date, booking.startsAt)].append(booking)

    risks = []
    for (salon_id, booking_date, starts_at), grouped_bookings in groups.items():
        if len(grouped_bookings) <= 1:
            continue

        first = grouped_bookings[0]
        risks.append(
            {
                "salon_id": salon_id,
                "salon_name": first.salonName or salon_id,
                "date": booking_date,
                "starts_at": starts_at,
                "count": len(grouped_bookings),
                "booking_ids": [booking.id for booking in grouped_bookings],
            },
        )

    return sorted(risks, key=lambda item: (-int(item["count"]), str(item["date"])))


def _to_chart_rows(
    values: dict[str, int] | Counter[str] | defaultdict[str, int],
    labels: dict[str, str],
    limit: int = 6,
) -> list[ChartRow]:
    rows = [
        ChartRow(
            id=key,
            label=labels.get(key, key),
            value=value,
        )
        for key, value in values.items()
    ]
    return sorted(rows, key=lambda row: row.value, reverse=True)[:limit]

