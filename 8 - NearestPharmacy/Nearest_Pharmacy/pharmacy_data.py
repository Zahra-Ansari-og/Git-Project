"""Data loading and geographic calculations for the pharmacy finder."""

import json
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union


KML_NAMESPACE = "{http://www.opengis.net/kml/2.2}"


@dataclass
class Pharmacy:
    """Store the available information for one pharmacy."""

    osm_id: str
    name: str
    longitude: float
    latitude: float
    status: str
    phone: str = ""
    address: str = ""


def load_pharmacies(file_path: str | Path) -> list[Pharmacy]:
    """Read pharmacy records from a KML file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"KML file not found: {path}")

    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"Could not parse KML file: {path}") from exc

    pharmacies: list[Pharmacy] = []

    for placemark in root.iter(f"{KML_NAMESPACE}Placemark"):
        attributes: dict[str, str] = {}
        for item in placemark.iter(f"{KML_NAMESPACE}SimpleData"):
            field_name = item.get("name")
            if field_name:
                attributes[field_name] = item.text or ""

        coordinates = placemark.find(
            f".//{KML_NAMESPACE}Point/{KML_NAMESPACE}coordinates"
        )
        if coordinates is None or not coordinates.text:
            continue

        try:
            coordinate_values = coordinates.text.strip().split(",")
            longitude = float(coordinate_values[0])
            latitude = float(coordinate_values[1])
        except (ValueError, IndexError):
            continue

        name_element = placemark.find(f"{KML_NAMESPACE}name")
        name = (
            (name_element.text or "").strip()
            if name_element is not None
            else ""
        )
        if not name:
            name = attributes.get("name", "").strip()

        is_disused = (
            attributes.get("disused:amenity") == "pharmacy"
            or attributes.get("amenity") == "disused"
            or attributes.get("disused") == "yes"
        )
        status = "inactive" if is_disused else "unknown"

        phone = (
            attributes.get("phone")
            or attributes.get("contact:phone")
            or ""
        )
        address = (
            attributes.get("addr:full")
            or attributes.get("address")
            or ""
        )

        pharmacies.append(
            Pharmacy(
                osm_id=attributes.get("@id") or attributes.get("id", ""),
                name=name,
                longitude=longitude,
                latitude=latitude,
                status=status,
                phone=phone,
                address=address,
            )
        )

    return pharmacies


def calculate_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """Calculate great-circle distance between two points, in kilometers."""
    earth_radius_km = 6371.0

    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad

    haversine_value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad)
        * math.cos(lat2_rad)
        * math.sin(delta_lon / 2) ** 2
    )
    # Protect sqrt() from tiny floating-point overshoots.
    haversine_value = min(1.0, max(0.0, haversine_value))

    central_angle = 2 * math.atan2(
        math.sqrt(haversine_value),
        math.sqrt(1.0 - haversine_value),
    )
    return earth_radius_km * central_angle


def find_nearest_pharmacy(
    user_lat: float,
    user_lon: float,
    pharmacies: list[Pharmacy],
) -> tuple[Optional[Pharmacy], Optional[float]]:
    """Return the nearest pharmacy and its distance in kilometers."""
    if not pharmacies:
        return None, None

    nearest_pharmacy: Optional[Pharmacy] = None
    min_distance = float("inf")

    for pharmacy in pharmacies:
        distance = calculate_distance(
            user_lat,
            user_lon,
            pharmacy.latitude,
            pharmacy.longitude,
        )
        if distance < min_distance:
            min_distance = distance
            nearest_pharmacy = pharmacy

    return nearest_pharmacy, min_distance


def load_country_boundary(file_path: str | Path) -> BaseGeometry:
    """Load and validate the country's boundary from a GeoJSON file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Boundary file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            geojson_data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Could not parse GeoJSON file: {path}") from exc

    geojson_type = geojson_data.get("type")

    if geojson_type == "FeatureCollection":
        features = geojson_data.get("features", [])
        geometries = [
            shape(feature["geometry"])
            for feature in features
            if feature.get("geometry") is not None
        ]
        if not geometries:
            raise ValueError("GeoJSON FeatureCollection contains no geometries.")
        boundary = unary_union(geometries)

    elif geojson_type == "Feature":
        geometry_data = geojson_data.get("geometry")
        if geometry_data is None:
            raise ValueError("GeoJSON Feature does not contain a geometry.")
        boundary = shape(geometry_data)

    else:
        boundary = shape(geojson_data)

    if boundary.is_empty:
        raise ValueError("Country boundary geometry is empty.")
    if not boundary.is_valid:
        raise ValueError("Country boundary geometry is invalid.")

    return boundary


def is_inside_country(
    latitude: float,
    longitude: float,
    boundary: BaseGeometry,
) -> bool:
    """Return True when a WGS84 point is inside or on the country boundary."""
    point = Point(longitude, latitude)  # Shapely uses (longitude, latitude).
    return boundary.covers(point)
