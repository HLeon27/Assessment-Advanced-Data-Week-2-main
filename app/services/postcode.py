"""County lookup for UK postcodes via postcodes.io."""
import logging
import re

import requests

logger = logging.getLogger(__name__)

API_URL = "https://api.postcodes.io/postcodes"
OUTCODE_URL = "https://api.postcodes.io/outcodes"
NEARBY_RADIUS_METRES = 2000
NEARBY_LIMIT = 100
TIMEOUT_SECONDS = 5
POSTCODE_PATTERN = re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$")
NO_COUNTY_CODE = "E99999999"


class InvalidPostcodeError(ValueError):
    """The postcode is malformed or does not exist."""


class PostcodeServiceError(RuntimeError):
    """The lookup service failed or returned unusable data."""


def lookup_postcode(postcode: str) -> dict:
    """Return the county name, ONS code and region for a postcode.

    Unitary authorities have no county, so the district is used instead. If the
    full postcode is unknown but its outward code (e.g. GU5) exists, the county
    of that area is used and a warning is logged.

    Raises:
        InvalidPostcodeError: if the postcode is malformed or unknown.
        PostcodeServiceError: if the lookup is unavailable or incomplete.
    """
    normalised = postcode.replace(" ", "").upper()
    if not POSTCODE_PATTERN.match(normalised):
        raise InvalidPostcodeError(f"Invalid postcode: {postcode!r}")

    try:
        response = requests.get(f"{API_URL}/{normalised}", timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise PostcodeServiceError("Postcode lookup is unavailable") from error

    if response.status_code == 404:
        return _lookup_outcode(postcode, normalised[:-3])
    if response.status_code != 200:
        raise PostcodeServiceError(
            f"Postcode lookup returned status {response.status_code}"
        )

    return _extract_county(response.json()["result"])


def _extract_county(result: dict) -> dict:
    """Pick the county (or district fallback) from a postcodes.io result."""
    codes = result.get("codes") or {}
    county_code = codes.get("admin_county")
    if result.get("admin_county") and county_code not in (None, NO_COUNTY_CODE):
        name, la_code = result["admin_county"], county_code
    else:
        name, la_code = result.get("admin_district"), codes.get("admin_district")

    if not name or not la_code:
        raise PostcodeServiceError("Postcode lookup returned no area")

    return {"name": name, "la_code": la_code, "region": result.get("region")}


def _get(url: str, params: dict | None = None):
    """GET a postcodes.io URL, turning network errors into service errors."""
    try:
        return requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise PostcodeServiceError("Postcode lookup is unavailable") from error


def _lookup_outcode(postcode: str, outcode: str) -> dict:
    """Return the county near an outward code when the full postcode is unknown.

    The outward code must exist. Its centre is reverse geocoded and a postcode
    in the same outward code is preferred, otherwise the nearest one is used.
    """
    response = _get(f"{OUTCODE_URL}/{outcode}")
    if response.status_code == 404:
        raise InvalidPostcodeError(f"Unknown postcode: {postcode!r}")
    if response.status_code != 200:
        raise PostcodeServiceError(
            f"Postcode lookup returned status {response.status_code}"
        )
    centre = response.json()["result"]

    response = _get(
        API_URL,
        {
            "lon": centre["longitude"],
            "lat": centre["latitude"],
            "radius": NEARBY_RADIUS_METRES,
            "limit": NEARBY_LIMIT,
        },
    )
    if response.status_code != 200:
        raise PostcodeServiceError(
            f"Postcode lookup returned status {response.status_code}"
        )
    nearby = response.json().get("result") or []
    if not nearby:
        raise PostcodeServiceError("Postcode lookup returned no area")

    match = next((r for r in nearby if r.get("outcode") == outcode), nearby[0])
    logger.warning(
        "Postcode %s not found; using the area of outward code %s", postcode, outcode
    )
    return _extract_county(match)
