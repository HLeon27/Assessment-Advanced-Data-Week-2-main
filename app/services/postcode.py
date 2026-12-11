"""County lookup for UK postcodes via postcodes.io."""
import re

import requests

API_URL = "https://api.postcodes.io/postcodes"
TIMEOUT_SECONDS = 5
POSTCODE_PATTERN = re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$")
NO_COUNTY_CODE = "E99999999"


class InvalidPostcodeError(ValueError):
    """The postcode is malformed or does not exist."""


class PostcodeServiceError(RuntimeError):
    """The lookup service failed or returned unusable data."""


def lookup_postcode(postcode: str) -> dict:
    """Return the county name, ONS code and region for a postcode.

    Unitary authorities have no county, so the district is used instead.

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
        raise InvalidPostcodeError(f"Unknown postcode: {postcode!r}")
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
