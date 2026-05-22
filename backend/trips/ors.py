from __future__ import annotations

import os
from dataclasses import dataclass

import requests


class OpenRouteServiceError(RuntimeError):
    pass


@dataclass(frozen=True)
class GeocodedLocation:
    label: str
    lat: float
    lng: float


@dataclass(frozen=True)
class RouteLeg:
    distance_miles: float
    duration_hours: float


@dataclass(frozen=True)
class RoutePlan:
    total_miles: float
    total_drive_hours: float
    geometry: dict
    waypoints: list[dict]
    legs: list[RouteLeg]


class OpenRouteServiceClient:
    base_url = "https://api.openrouteservice.org"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("ORS_API_KEY")
        if not self.api_key or self.api_key in {"replace-me", "replace-with-your-openrouteservice-key"}:
            raise OpenRouteServiceError("ORS_API_KEY is required to calculate routes.")

    def build_route(self, current_location: str, pickup_location: str, dropoff_location: str) -> RoutePlan:
        current = self.geocode(current_location)
        pickup = self.geocode(pickup_location)
        dropoff = self.geocode(dropoff_location)
        directions = self.directions([current, pickup, dropoff])
        segments = directions["features"][0]["properties"]["segments"]
        geometry = directions["features"][0]["geometry"]
        legs = [
            RouteLeg(distance_miles=segment["distance"] / 1609.344, duration_hours=segment["duration"] / 3600)
            for segment in segments
        ]
        return RoutePlan(
            total_miles=sum(leg.distance_miles for leg in legs),
            total_drive_hours=sum(leg.duration_hours for leg in legs),
            geometry=geometry,
            waypoints=[
                {"lat": current.lat, "lng": current.lng, "label": current.label},
                {"lat": pickup.lat, "lng": pickup.lng, "label": pickup.label},
                {"lat": dropoff.lat, "lng": dropoff.lng, "label": dropoff.label},
            ],
            legs=legs,
        )

    def geocode(self, query: str) -> GeocodedLocation:
        response = requests.get(
            f"{self.base_url}/geocode/search",
            params={"api_key": self.api_key, "text": query, "size": 1},
            timeout=15,
        )
        if response.status_code >= 400:
            raise OpenRouteServiceError(f"Could not geocode '{query}'.")
        features = response.json().get("features", [])
        if not features:
            raise OpenRouteServiceError(f"No location found for '{query}'.")
        feature = features[0]
        lng, lat = feature["geometry"]["coordinates"]
        return GeocodedLocation(label=feature["properties"].get("label", query), lat=lat, lng=lng)

    def directions(self, points: list[GeocodedLocation]) -> dict:
        coordinates = [[point.lng, point.lat] for point in points]
        response = requests.post(
            f"{self.base_url}/v2/directions/driving-hgv/geojson",
            headers={"Authorization": self.api_key, "Content-Type": "application/json"},
            json={"coordinates": coordinates, "units": "m"},
            timeout=30,
        )
        if response.status_code >= 400:
            raise OpenRouteServiceError("OpenRouteService could not calculate this route.")
        return response.json()
