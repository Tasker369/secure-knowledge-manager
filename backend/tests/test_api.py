from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

CSRF_HEADER = "X-CSRF-Token"


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


def login(test_client: TestClient) -> str:
    response = test_client.post(
        "/auth/login",
        data={"username": "admin", "password": "test-admin-password"},  # pragma: allowlist secret
    )
    assert response.status_code == 200, response.text
    return response.json()["csrf_token"]


def test_notes_tag_filter_search_and_semantic_guard(client: TestClient) -> None:
    csrf = login(client)
    headers = {CSRF_HEADER: csrf}

    created = client.post(
        "/notes",
        headers=headers,
        json={"title": "Alpha", "content": "hello world", "tags": ["work"]},
    )
    assert created.status_code == 201, created.text
    note_id = created.json()["id"]

    client.post(
        "/notes",
        headers=headers,
        json={"title": "Beta", "content": "another note", "tags": ["personal"]},
    )

    filtered = client.get("/notes?tag=work")
    assert filtered.status_code == 200
    assert [item["title"] for item in filtered.json()] == ["Alpha"]

    found = client.get("/search?q=hello")
    assert found.status_code == 200
    assert any(item["id"] == note_id for item in found.json())

    # Semantic search is unavailable until AI is enabled with a key.
    semantic = client.get("/search/semantic?q=hello")
    assert semantic.status_code == 503

    updated = client.put(
        f"/notes/{note_id}",
        headers=headers,
        json={"title": "Alpha updated"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Alpha updated"

    deleted = client.delete(f"/notes/{note_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404


def test_refresh_token_rotation(client: TestClient) -> None:
    csrf = login(client)
    old_refresh = client.cookies.get("pkm_refresh")
    assert old_refresh

    rotated = client.post("/auth/refresh", headers={CSRF_HEADER: csrf})
    assert rotated.status_code == 200, rotated.text
    new_csrf = rotated.json()["csrf_token"]
    assert new_csrf != csrf

    # The consumed token cannot be replayed.
    client.cookies.set("pkm_refresh", old_refresh)
    replay = client.post("/auth/refresh", headers={CSRF_HEADER: new_csrf})
    assert replay.status_code == 401

    # Refreshing also requires the CSRF header.
    csrf = login(client)
    assert client.post("/auth/refresh").status_code == 403


def test_csrf_required_for_writes(client: TestClient) -> None:
    login(client)
    response = client.post(
        "/notes", json={"title": "No CSRF", "content": "", "tags": []}
    )
    assert response.status_code == 403


def test_audit_log_records_events_without_note_content(client: TestClient) -> None:
    csrf = login(client)
    created = client.post(
        "/notes",
        headers={CSRF_HEADER: csrf},
        json={"title": "Secret title", "content": "SECRET BODY", "tags": []},
    )
    assert created.status_code == 201

    response = client.get("/audit?limit=50")
    assert response.status_code == 200
    events = response.json()
    assert any(event["event"] == "auth.login_success" for event in events)
    assert any(event["event"] == "note.created" for event in events)
    assert all("SECRET BODY" not in str(event) for event in events)
    assert all("Secret title" not in str(event) for event in events)


def test_attachment_upload_download_delete(client: TestClient) -> None:
    csrf = login(client)
    headers = {CSRF_HEADER: csrf}

    uploaded = client.post(
        "/attachments",
        headers=headers,
        files={"file": ("../evil.txt", b"hello attachment", "text/plain")},
    )
    assert uploaded.status_code == 201, uploaded.text
    filename = uploaded.json()["filename"]
    assert "/" not in filename and ".." not in filename

    downloaded = client.get(f"/attachments/{filename}")
    assert downloaded.status_code == 200
    assert downloaded.content == b"hello attachment"

    deleted = client.delete(f"/attachments/{filename}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/attachments/{filename}").status_code == 404
