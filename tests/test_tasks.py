import pytest


def _get_token(client, email="taskuser@example.com", password="password123"):
    client.post("/auth/signup", json={"email": email, "password": password})
    response = client.post("/auth/login", data={"username": email, "password": password})
    return response.json()["access_token"]


def _auth_headers(client):
    token = _get_token(client)
    return {"Authorization": f"Bearer {token}"}


def test_create_task(client):
    headers = _auth_headers(client)
    response = client.post("/tasks/", json={"title": "Write tests"}, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Write tests"
    assert data["status"] == "pending"


def test_cannot_create_task_without_auth(client):
    response = client.post("/tasks/", json={"title": "No auth"})
    assert response.status_code == 401


def test_list_tasks_only_returns_own_tasks(client):
    headers_a = _auth_headers(client)
    client.post("/tasks/", json={"title": "Alice's task"}, headers=headers_a)

    headers_b = {"Authorization": f"Bearer {_get_token(client, 'other@example.com')}"}
    client.post("/tasks/", json={"title": "Other user's task"}, headers=headers_b)

    response = client.get("/tasks/", headers=headers_a)
    titles = [t["title"] for t in response.json()]
    assert "Alice's task" in titles
    assert "Other user's task" not in titles


def test_update_task_status(client):
    headers = _auth_headers(client)
    created = client.post("/tasks/", json={"title": "Update me"}, headers=headers).json()

    response = client.put(
        f"/tasks/{created['id']}", json={"status": "done"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_delete_task_is_soft_delete(client):
    headers = _auth_headers(client)
    created = client.post("/tasks/", json={"title": "Delete me"}, headers=headers).json()

    delete_response = client.delete(f"/tasks/{created['id']}", headers=headers)
    assert delete_response.status_code == 204

    # a soft-deleted task shouldn't show up in a normal GET anymore
    get_response = client.get(f"/tasks/{created['id']}", headers=headers)
    assert get_response.status_code == 404


def test_get_nonexistent_task_returns_404(client):
    headers = _auth_headers(client)
    response = client.get("/tasks/99999", headers=headers)
    assert response.status_code == 404
