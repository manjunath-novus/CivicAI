from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.app.api.v1 import notifications


@pytest.fixture
def context(monkeypatch):

    actor = SimpleNamespace(
        id=1,
        is_active=True,
    )

    db = MagicMock()
    repository = MagicMock()

    repository.list_for_user.return_value = ([], 0)
    repository.unread_count.return_value = 3
    repository.mark_all_read.return_value = 3
    repository.mark_read.return_value = None

    monkeypatch.setattr(
        notifications,
        "NotificationRepository",
        lambda _db: repository,
    )

    app = FastAPI()

    app.include_router(
        notifications.router,
        prefix="/api/v1",
    )

    app.dependency_overrides[
        notifications.get_current_user
    ] = lambda: actor

    app.dependency_overrides[
        notifications.get_db
    ] = lambda: db

    with TestClient(app) as client:

        yield SimpleNamespace(
            client=client,
            actor=actor,
            db=db,
            repository=repository,
            app=app,
        )


BASE = "/api/v1/notifications"


def test_lists_notifications(context):

    response = context.client.get(BASE)

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}

    context.repository.list_for_user.assert_called_once_with(
        user_id=1,
        skip=0,
        limit=20,
        unread_only=False,
    )


def test_returns_unread_count(context):

    response = context.client.get(
        f"{BASE}/unread-count"
    )

    assert response.json() == {"unread_count": 3}


def test_marks_all_notifications_read(context):

    response = context.client.patch(
        f"{BASE}/read-all"
    )

    assert response.status_code == 200
    assert response.json() == {"updated_count": 3}

    context.db.commit.assert_called_once()


def test_returns_404_for_unowned_notification(context):

    response = context.client.patch(
        f"{BASE}/99/read"
    )

    assert response.status_code == 404

    context.repository.mark_read.assert_called_once_with(
        1, 99
    )

    context.db.commit.assert_not_called()


def test_rejects_invalid_pagination(context):

    response = context.client.get(
        f"{BASE}?limit=101"
    )

    assert response.status_code == 422


def test_denies_inactive_user(context):

    context.actor.is_active = False

    response = context.client.get(BASE)

    assert response.status_code == 403

    context.repository.list_for_user.assert_not_called()


def test_denies_unauthenticated_user(context):

    def reject():
        raise HTTPException(status_code=401)

    context.app.dependency_overrides[
        notifications.get_current_user
    ] = reject

    response = context.client.get(BASE)

    assert response.status_code == 401