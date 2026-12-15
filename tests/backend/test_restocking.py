"""
Tests for restocking order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restocking_orders():
    """Submitted orders live in module-level memory; reset so tests stay independent."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


def _forecast(client, sku):
    forecasts = client.get("/api/demand").json()
    return next(f for f in forecasts if f["item_sku"] == sku)


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_demand_forecasts_have_cost_and_lead_time(self, client):
        """Forecast items must carry the pricing fields restocking depends on."""
        data = client.get("/api/demand").json()
        assert len(data) > 0
        for forecast in data:
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0

    def test_get_restocking_orders_empty(self, client):
        """No orders exist before any submission."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """A valid order returns 201 with totals computed from the catalog."""
        forecast = _forecast(client, "WDG-001")
        payload = {"budget": 10000, "items": [{"sku": "WDG-001", "quantity": 100}]}

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["budget"] == 10000
        assert abs(order["total_cost"] - 100 * forecast["unit_cost"]) < 0.01
        assert order["lead_time_days"] == forecast["lead_time_days"]
        assert "T" in order["submitted_at"]
        assert "T" in order["expected_delivery"]
        assert order["items"][0]["name"] == forecast["item_name"]

    def test_order_lead_time_is_longest_item(self, client):
        """Lead time of the order equals the slowest item."""
        fast = _forecast(client, "FLT-405")
        slow = _forecast(client, "MTR-304")
        payload = {
            "budget": 100000,
            "items": [
                {"sku": "FLT-405", "quantity": 10},
                {"sku": "MTR-304", "quantity": 10},
            ],
        }

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201
        assert response.json()["lead_time_days"] == max(
            fast["lead_time_days"], slow["lead_time_days"]
        )

    def test_create_order_ignores_client_prices(self, client):
        """Client-supplied prices are ignored; the server catalog is the source of truth."""
        forecast = _forecast(client, "WDG-001")
        payload = {
            "budget": 10000,
            "items": [{"sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}],
        }

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201
        assert abs(response.json()["total_cost"] - 10 * forecast["unit_cost"]) < 0.01

    def test_create_order_over_budget(self, client):
        """An order that exceeds the budget is rejected."""
        payload = {"budget": 1, "items": [{"sku": "WDG-001", "quantity": 100}]}

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_create_order_empty_items(self, client):
        """An order with no items is rejected."""
        response = client.post("/api/restocking-orders", json={"budget": 5000, "items": []})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_order_unknown_sku(self, client):
        """An unknown SKU is rejected."""
        payload = {"budget": 5000, "items": [{"sku": "NOPE-999", "quantity": 1}]}

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_order_non_positive_quantity(self, client):
        """Zero or negative quantities are rejected."""
        payload = {"budget": 5000, "items": [{"sku": "WDG-001", "quantity": 0}]}

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_create_order_invalid_body(self, client):
        """A malformed body fails Pydantic validation."""
        response = client.post("/api/restocking-orders", json={"items": []})
        assert response.status_code == 422

    def test_get_restocking_orders_newest_first(self, client):
        """Submitted orders are listed newest first."""
        for qty in (1, 2):
            client.post(
                "/api/restocking-orders",
                json={"budget": 10000, "items": [{"sku": "WDG-001", "quantity": qty}]},
            )

        orders = client.get("/api/restocking-orders").json()
        assert len(orders) == 2
        assert orders[0]["items"][0]["quantity"] == 2
        assert orders[1]["items"][0]["quantity"] == 1
        assert orders[0]["order_number"] != orders[1]["order_number"]
