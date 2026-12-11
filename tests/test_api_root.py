"""Tests for the root endpoint."""


def test_root_welcomes_and_lists_endpoints(client) -> None:
    """The root returns a JSON welcome pointing at the available endpoints."""
    response = client.get("/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "Welcome to Pangolin Protections API"
    assert body["endpoints"] == {
        "POST /log": "Record a sale (postcode, sku, quantity, optional date)",
        "GET /health": "Check the API and its database are up",
        "GET /report": "Sales summary and forecast (?month=&year=, ?quarter=&year= or ?year=)",
    }


def test_root_rejects_post(client) -> None:
    """The root is read-only."""
    assert client.post("/").status_code == 405
