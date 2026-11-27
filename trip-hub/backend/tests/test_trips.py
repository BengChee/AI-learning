from fastapi.testclient import TestClient


def test_create_list_delete_trip(client: TestClient) -> None:
    created = client.post(
        "/trips",
        json={"name": "Japan 2027", "region": "Japan", "home_currency": "MYR"},
    )
    assert created.status_code == 201
    trip = created.json()
    assert trip["name"] == "Japan 2027"
    assert trip["home_currency"] == "MYR"

    listed = client.get("/trips")
    assert [t["id"] for t in listed.json()] == [trip["id"]]

    assert client.delete(f"/trips/{trip['id']}").status_code == 204
    assert client.get("/trips").json() == []


def test_delete_missing_trip_returns_404(client: TestClient) -> None:
    assert client.delete("/trips/999").status_code == 404


def test_rejects_end_before_start(client: TestClient) -> None:
    response = client.post(
        "/trips",
        json={"name": "Bad dates", "start_date": "2027-05-10", "end_date": "2027-05-01"},
    )
    assert response.status_code == 422


def test_rejects_bad_currency(client: TestClient) -> None:
    response = client.post("/trips", json={"name": "Bad currency", "home_currency": "usd"})
    assert response.status_code == 422
