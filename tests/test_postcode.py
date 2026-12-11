"""Tests for the postcodes.io lookup."""
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.services.postcode import (
    InvalidPostcodeError,
    PostcodeServiceError,
    lookup_postcode,
)


def make_response(status: int = 200, result: dict | None = None) -> MagicMock:
    """Build a fake requests response."""
    response = MagicMock()
    response.status_code = status
    response.json.return_value = {"status": status, "result": result}
    return response


COUNTY_RESULT = {
    "region": "South East",
    "admin_county": "Surrey",
    "admin_district": "Guildford",
    "codes": {"admin_county": "E10000030", "admin_district": "E07000209"},
}

UNITARY_RESULT = {
    "region": "Yorkshire and The Humber",
    "admin_county": None,
    "admin_district": "Kingston upon Hull, City of",
    "codes": {"admin_county": "E99999999", "admin_district": "E06000010"},
}


@patch("app.services.postcode.requests.get")
def test_returns_county_details(mock_get: MagicMock) -> None:
    """The county, its code and region come from the API response."""
    mock_get.return_value = make_response(result=COUNTY_RESULT)

    assert lookup_postcode("GU1 1AA") == {
        "name": "Surrey",
        "la_code": "E10000030",
        "region": "South East",
    }


@patch("app.services.postcode.requests.get")
def test_normalises_postcode_in_url(mock_get: MagicMock) -> None:
    """Spaces are removed and letters upper-cased before the request."""
    mock_get.return_value = make_response(result=COUNTY_RESULT)

    lookup_postcode("gu1 1aa")

    assert mock_get.call_args.args[0].endswith("/postcodes/GU11AA")
    assert mock_get.call_args.kwargs["timeout"] > 0


@patch("app.services.postcode.requests.get")
def test_falls_back_to_district_when_no_county(mock_get: MagicMock) -> None:
    """Unitary authorities have no county, so the district is used."""
    mock_get.return_value = make_response(result=UNITARY_RESULT)

    assert lookup_postcode("HU6 8JA") == {
        "name": "Kingston upon Hull, City of",
        "la_code": "E06000010",
        "region": "Yorkshire and The Humber",
    }


@patch("app.services.postcode.requests.get")
def test_unknown_postcode_raises_invalid(mock_get: MagicMock) -> None:
    """A 404 from the API means the postcode does not exist."""
    mock_get.return_value = make_response(status=404)

    with pytest.raises(InvalidPostcodeError):
        lookup_postcode("ZZ99 9ZZ")


@pytest.mark.parametrize("postcode", ["", "NOTAPOSTCODE", "12345", "GU1 1AA/../x"])
@patch("app.services.postcode.requests.get")
def test_malformed_postcode_never_calls_api(
    mock_get: MagicMock, postcode: str
) -> None:
    """Obviously malformed input is rejected locally."""
    with pytest.raises(InvalidPostcodeError):
        lookup_postcode(postcode)

    mock_get.assert_not_called()


@patch("app.services.postcode.requests.get")
def test_network_error_raises_service_error(mock_get: MagicMock) -> None:
    """Connection problems are reported, not silently defaulted."""
    mock_get.side_effect = requests.ConnectionError("down")

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")


@pytest.mark.parametrize("status", [429, 500, 503])
@patch("app.services.postcode.requests.get")
def test_unexpected_status_raises_service_error(
    mock_get: MagicMock, status: int
) -> None:
    """Non-200/404 responses mean the lookup service is unavailable."""
    mock_get.return_value = make_response(status=status)

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")


@patch("app.services.postcode.requests.get")
def test_response_without_area_raises_service_error(mock_get: MagicMock) -> None:
    """A valid postcode with no usable area (e.g. no district) cannot be recorded."""
    mock_get.return_value = make_response(
        result={"region": None, "admin_county": None, "admin_district": None,
                "codes": {}}
    )

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")
