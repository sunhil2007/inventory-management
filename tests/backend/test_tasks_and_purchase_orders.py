"""
Tests for the /api/tasks and /api/purchase-orders endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_state():
    """Both stores are module-level in-memory lists; keep tests independent."""
    tasks_before = list(main.tasks)
    pos_before = list(main.purchase_orders)
    main.tasks.clear()
    yield
    main.tasks[:] = tasks_before
    main.purchase_orders[:] = pos_before


class TestTasks:
    def test_list_starts_empty(self, client):
        assert client.get("/api/tasks").json() == []

    def test_create_toggle_delete(self, client):
        r = client.post("/api/tasks", json={"title": " Check stock ", "priority": "high", "dueDate": "2026-12-20"})
        assert r.status_code == 201
        task = r.json()
        assert task["title"] == "Check stock" and task["status"] == "pending"
        assert task["id"] >= 1000

        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "pending"

        assert client.delete(f"/api/tasks/{task['id']}").status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_validation_and_missing(self, client):
        assert client.post("/api/tasks", json={"title": "  ", "dueDate": "2026-12-20"}).status_code == 400
        assert client.post("/api/tasks", json={"title": "x", "priority": "urgent", "dueDate": "2026-12-20"}).status_code == 400
        assert client.patch("/api/tasks/99999").status_code == 404
        assert client.delete("/api/tasks/99999").status_code == 404


class TestPurchaseOrders:
    def _payload(self, backlog_id):
        return {"backlog_item_id": backlog_id, "supplier_name": "Acme", "quantity": 10,
                "unit_cost": 2.5, "expected_delivery_date": "2026-12-31"}

    def test_create_and_fetch(self, client):
        backlog_id = client.get("/api/backlog").json()[0]["id"]
        r = client.post("/api/purchase-orders", json=self._payload(backlog_id))
        assert r.status_code == 201
        po = r.json()
        assert po["backlog_item_id"] == backlog_id and po["status"] == "pending"
        assert client.get(f"/api/purchase-orders/{backlog_id}").json()["id"] == po["id"]
        flagged = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert flagged["has_purchase_order"] is True

    def test_duplicate_unknown_and_invalid(self, client):
        backlog_id = client.get("/api/backlog").json()[0]["id"]
        assert client.post("/api/purchase-orders", json=self._payload(backlog_id)).status_code == 201
        assert client.post("/api/purchase-orders", json=self._payload(backlog_id)).status_code == 409
        assert client.post("/api/purchase-orders", json=self._payload("nope")).status_code == 404
        other = client.get("/api/backlog").json()[1]["id"]
        bad = self._payload(other) | {"quantity": 0}
        assert client.post("/api/purchase-orders", json=bad).status_code == 400
        assert client.get("/api/purchase-orders/nope").status_code == 404
