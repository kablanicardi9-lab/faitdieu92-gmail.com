from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator


class PropertyType(str, Enum):
    apartment = "apartment"
    house = "house"
    land = "land"
    parking = "parking"
    office = "office"
    retail = "retail"
    building = "building"
    other = "other"


class ListingStatus(str, Enum):
    for_sale = "for_sale"
    for_rent = "for_rent"
    sold = "sold"
    rented = "rented"
    pending = "pending"


def _normalize_string(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return str(value)


def _parse_float(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if s == "" or s.lower() in {"nan", "none", "null", "-", "--"}:
        return None
    # Keep digits, separators, decimal signs
    s = s.replace("€", "").replace("EUR", "").replace("euro", "").replace(" ", "")
    # Convert French decimals: "1 234,56" -> "1234.56"
    s = s.replace(",", ".")
    # Remove any character that is not digit or dot or minus
    s = re.sub(r"[^0-9.\-]", "", s)
    if s.count(".") > 1:
        # If multiple dots, keep the last as decimal separator
        parts = s.split(".")
        s = "".join(parts[:-1]) + "." + parts[-1]
    try:
        return float(s)
    except ValueError:
        return None


def _parse_int(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    s = str(value).strip()
    if s == "" or s.lower() in {"nan", "none", "null", "-", "--"}:
        return None
    # Extract first integer-like pattern
    m = re.search(r"-?\d+", s.replace(" ", ""))
    if not m:
        return None
    try:
        return int(m.group(0))
    except ValueError:
        return None


def _normalize_energy_letter(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip().upper()
    if not s:
        return None
    # Accept forms like "A", "A1", "Classe A"
    m = re.search(r"[A-G]", s)
    return m.group(0) if m else None


def _normalize_list_maybe(value: Optional[str | List[str]]) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [v for v in (x.strip() for x in value) if v]
    s = str(value).strip()
    if not s or s.lower() in {"[]", "nan", "none", "null"}:
        return []
    # Try to split by common separators
    if "|" in s:
        parts = s.split("|")
    elif ";" in s:
        parts = s.split(";")
    else:
        parts = s.split(",")
    return [p.strip() for p in parts if p.strip()]


class Address(BaseModel):
    street_address: Optional[str] = Field(default=None)
    postal_code: Optional[str] = Field(default=None)
    city: Optional[str] = Field(default=None)
    region: Optional[str] = Field(default=None)
    country: Optional[str] = Field(default="France")

    @field_validator("street_address", "postal_code", "city", "region", "country", mode="before")
    @classmethod
    def _strip(cls, v: Optional[str]) -> Optional[str]:
        return _normalize_string(v)


class PropertyListing(BaseModel):
    # Core identity
    external_id: Optional[str] = Field(default=None, description="Source-specific unique identifier")
    source: str = Field(default="victoire-immo")
    url: Optional[str] = Field(default=None)

    # Descriptive
    title: Optional[str] = None
    description: Optional[str] = None
    property_type: Optional[PropertyType] = None
    status: Optional[ListingStatus] = None

    # Numbers
    price: Optional[float] = None
    currency: str = Field(default="EUR")
    area_sqm: Optional[float] = None
    land_area_sqm: Optional[float] = None
    rooms: Optional[int] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    floor: Optional[int] = None
    floor_total: Optional[int] = None
    year_built: Optional[int] = None

    # Energy
    energy_rating: Optional[str] = None  # A-G
    ges_rating: Optional[str] = None     # A-G

    # Location
    address: Address = Field(default_factory=Address)
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    # Media and agency
    images: List[str] = Field(default_factory=list)
    agency_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[EmailStr] = None

    # Times
    listed_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @field_validator(
        "title",
        "description",
        "currency",
        "agency_name",
        "contact_phone",
        "url",
        mode="before",
    )
    @classmethod
    def _strip(cls, v: Optional[str]) -> Optional[str]:
        return _normalize_string(v)

    @field_validator("price", mode="before")
    @classmethod
    def _price_from_any(cls, v: Optional[str]) -> Optional[float]:
        return _parse_float(v)

    @field_validator("area_sqm", "land_area_sqm", mode="before")
    @classmethod
    def _area_from_any(cls, v: Optional[str]) -> Optional[float]:
        return _parse_float(v)

    @field_validator(
        "rooms",
        "bedrooms",
        "bathrooms",
        "floor",
        "floor_total",
        "year_built",
        mode="before",
    )
    @classmethod
    def _ints_from_any(cls, v: Optional[str]) -> Optional[int]:
        return _parse_int(v)

    @field_validator("energy_rating", "ges_rating", mode="before")
    @classmethod
    def _energy_letter(cls, v: Optional[str]) -> Optional[str]:
        return _normalize_energy_letter(v)

    @field_validator("images", mode="before")
    @classmethod
    def _images_from_any(cls, v: Optional[str | List[str]]) -> List[str]:
        return _normalize_list_maybe(v)

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def _coords_from_any(cls, v: Optional[str]) -> Optional[float]:
        return _parse_float(v)
