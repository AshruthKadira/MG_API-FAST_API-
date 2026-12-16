from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from psycopg2 import OperationalError

from azure_app import app
from mg_receipt_api.app.modules.health import router


def test_database_readiness(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(router, "get_connection", connection)
    client = TestClient(app)
    assert client.get("/ready").json() == {"status": "ready"}
    connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value.execute.assert_called_once_with("SELECT 1")


def test_liveness_during_database_outage(monkeypatch):
    monkeypatch.setattr(router, "get_connection", MagicMock(side_effect=OperationalError("private-host")))
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
