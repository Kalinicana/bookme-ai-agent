"""Pydantic schemas for BookMe data, metrics, and reports."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    id: str
    email: str = ""
    name: str = ""
    role: Literal["admin", "owner", "user"] | str = "user"


class Salon(BaseModel):
    id: str
    name: str = ""
    category: str = ""
    ownerId: str = ""
    ownerEmail: str = ""
    active: bool = False
    approved: bool = False
    location: dict[str, Any] = Field(default_factory=dict)
    workingHours: dict[str, Any] = Field(default_factory=dict)


class Service(BaseModel):
    id: str
    salonId: str = ""
    name: str = ""
    priceRsd: int = 0
    durationMinutes: int = 0
    slotIntervalMinutes: int = 0
    availableTimeSlots: list[str] = Field(default_factory=list)
    status: Literal["active", "inactive"] | str = "active"


class Booking(BaseModel):
    id: str
    userId: str = ""
    userName: str = ""
    userEmail: str = ""
    salonId: str = ""
    salonName: str = ""
    ownerId: str = ""
    serviceId: str = ""
    serviceName: str = ""
    date: str = ""
    startsAt: str = ""
    endsAt: str = ""
    priceRsd: int = 0
    currency: str = "RSD"
    status: Literal["confirmed", "cancelled"] | str = "confirmed"


class FavoriteSalon(BaseModel):
    id: str
    userId: str = ""
    salonId: str = ""


class BookMeDataset(BaseModel):
    users: list[UserProfile] = Field(default_factory=list)
    salons: list[Salon] = Field(default_factory=list)
    services: list[Service] = Field(default_factory=list)
    bookings: list[Booking] = Field(default_factory=list)
    favorites: list[FavoriteSalon] = Field(default_factory=list)


class ChartRow(BaseModel):
    id: str
    label: str
    value: float | int
    helper: str | None = None


class BusinessMetrics(BaseModel):
    scope: Literal["admin", "owner"]
    generated_at: str
    period_days: int
    owner_email: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
    users_by_role: dict[str, int] = Field(default_factory=dict)
    revenue_by_salon: list[ChartRow] = Field(default_factory=list)
    bookings_by_salon: list[ChartRow] = Field(default_factory=list)
    bookings_by_service: list[ChartRow] = Field(default_factory=list)
    popular_days: list[ChartRow] = Field(default_factory=list)
    popular_slots: list[ChartRow] = Field(default_factory=list)
    salons_without_bookings: list[str] = Field(default_factory=list)
    salons_without_active_services: list[str] = Field(default_factory=list)
    services_without_bookings: list[str] = Field(default_factory=list)
    pending_approval_salons: list[str] = Field(default_factory=list)
    duplicate_booking_risks: list[dict[str, Any]] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    priority: Literal["P0", "P1", "P2"]
    audience: Literal["admin", "owner"]
    area: Literal[
        "booking",
        "revenue",
        "salon",
        "services",
        "risk",
        "data_quality",
    ]
    recommendation: str
    evidence: str
    expected_impact: str
    suggested_action: str


class Risk(BaseModel):
    priority: Literal["P0", "P1", "P2"]
    area: str
    risk: str
    evidence: str
    mitigation: str


class AgentReport(BaseModel):
    metadata: dict[str, Any] = Field(default_factory=dict)
    executive_summary: str
    key_metrics: dict[str, Any] = Field(default_factory=dict)
    insights: list[str] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

