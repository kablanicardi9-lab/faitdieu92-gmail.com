from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional

import pandas as pd

from .models import PropertyListing


@dataclass
class PipelineConfig:
    dedupe_on_columns: List[str] = None  # e.g., ["external_id", "url", "title", "price", "area_sqm"]

    def __post_init__(self) -> None:
        if self.dedupe_on_columns is None:
            self.dedupe_on_columns = [
                "external_id",
                "url",
                "title",
                "price",
                "area_sqm",
            ]


def _coalesce(value_primary: Optional[str], value_fallback: Optional[str]) -> Optional[str]:
    return value_primary if value_primary not in (None, "", float("nan")) else value_fallback


def _row_to_listing(row: pd.Series) -> PropertyListing:
    # Map flexible columns; tolerate missing keys
    get = lambda key: row[key] if key in row and pd.notna(row[key]) else None
    return PropertyListing(
        external_id=get("external_id") or get("id") or get("ref") or get("reference"),
        url=get("url") or get("link"),
        title=get("title") or get("name"),
        description=get("description") or get("desc"),
        property_type=get("property_type") or get("type"),
        status=get("status"),
        price=get("price") or get("prix") or get("amount"),
        currency=get("currency") or get("devise") or "EUR",
        area_sqm=get("area_sqm") or get("surface") or get("surface_m2") or get("area"),
        land_area_sqm=get("land_area_sqm") or get("surface_terrain") or get("land_area"),
        rooms=get("rooms") or get("pieces") or get("nb_pieces"),
        bedrooms=get("bedrooms") or get("chambres") or get("nb_chambres"),
        bathrooms=get("bathrooms") or get("sdb") or get("bath"),
        floor=get("floor") or get("etage"),
        floor_total=get("floor_total") or get("nb_etages"),
        year_built=get("year_built") or get("annee_construction"),
        energy_rating=get("dpe") or get("energy_rating"),
        ges_rating=get("ges") or get("ges_rating"),
        address={
            "street_address": get("street_address") or get("adresse") or get("address"),
            "postal_code": get("postal_code") or get("cp") or get("code_postal"),
            "city": get("city") or get("ville"),
            "region": get("region"),
            "country": get("country") or "France",
        },
        latitude=get("lat") or get("latitude"),
        longitude=get("lng") or get("longitude"),
        images=get("images") or get("photos") or get("pictures"),
        agency_name=get("agency") or get("agency_name") or get("agence"),
        contact_phone=get("phone") or get("contact_phone") or get("telephone"),
        contact_email=get("email") or get("contact_email"),
        listed_at=get("listed_at"),
        updated_at=get("updated_at"),
    )


def read_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=True, na_values=["", " ", "NA", "N/A", "null", "None", "-", "--"])\
        .rename(columns=lambda c: c.strip())


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    # Convert rows through the Pydantic model to normalize and coerce types
    listings: List[PropertyListing] = []
    for _, row in df.iterrows():
        listing = _row_to_listing(row)
        listings.append(listing)
    # Convert to DataFrame
    records = [l.model_dump() for l in listings]
    return pd.DataFrame.from_records(records)


def deduplicate(df: pd.DataFrame, config: Optional[PipelineConfig] = None) -> pd.DataFrame:
    if config is None:
        config = PipelineConfig()
    subset = [c for c in config.dedupe_on_columns if c in df.columns]
    if not subset:
        return df
    # Fill NaN with none-equivalents for dedupe consistency
    tmp = df.copy()
    for c in subset:
        if c in tmp.columns:
            tmp[c] = tmp[c].fillna("__NA__")
    deduped = tmp.drop_duplicates(subset=subset, keep="first").replace({"__NA__": pd.NA})
    return deduped.reset_index(drop=True)


def run_pipeline(csv_path: str, *, dedupe: bool = True, config: Optional[PipelineConfig] = None) -> pd.DataFrame:
    df_raw = read_csv(csv_path)
    df_norm = normalize(df_raw)
    if dedupe:
        df_norm = deduplicate(df_norm, config=config)
    return df_norm
