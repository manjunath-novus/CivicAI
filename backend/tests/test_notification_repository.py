import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.models.notification import Notification

from backend.app.repositories.notification_repository import (
    NotificationRepository,
)


@pytest.fixture
def repository():

    engine = create_engine("sqlite:///:memory:")

    Notification.__table__.create(engine)

    try:
        with Session(engine) as db:
            yield NotificationRepository(db)
    finally:
        engine.dispose()


def create_notification(repository, user_id=1):

    notification = repository.create(
        user_id=user_id,
        complaint_id=None,
        event_type="complaint_registered",
        title="Complaint registered",
        message="Your complaint was registered.",
    )

    repository.db.flush()

    return notification


def test_creates_notification(repository):

    notification = create_notification(repository)

    assert notification.id is not None
    assert notification.read_at is None


def test_lists_only_current_user_notifications(repository):

    create_notification(repository, 1)
    create_notification(repository, 2)

    items, total = repository.list_for_user(1)

    assert total == 1
    assert items[0].user_id == 1


def test_counts_only_unread_notifications(repository):

    first = create_notification(repository)
    create_notification(repository)

    repository.mark_read(1, first.id)

    assert repository.unread_count(1) == 1


def test_mark_read_is_idempotent(repository):

    notification = create_notification(repository)

    first = repository.mark_read(1, notification.id)
    timestamp = first.read_at

    second = repository.mark_read(1, notification.id)

    assert timestamp is not None
    assert second.read_at == timestamp


def test_cannot_mark_another_users_notification(repository):

    notification = create_notification(repository, 2)

    assert repository.mark_read(1, notification.id) is None
    assert repository.unread_count(2) == 1


def test_mark_all_read_is_user_scoped(repository):

    create_notification(repository, 1)
    create_notification(repository, 1)
    create_notification(repository, 2)

    assert repository.mark_all_read(1) == 2

    assert repository.unread_count(1) == 0
    assert repository.unread_count(2) == 1


def test_mark_all_read_is_idempotent(repository):

    create_notification(repository)

    assert repository.mark_all_read(1) == 1
    assert repository.mark_all_read(1) == 0


def test_filters_unread_notifications(repository):

    first = create_notification(repository)
    second = create_notification(repository)

    repository.mark_read(1, first.id)

    items, total = repository.list_for_user(
        1, unread_only=True,
    )

    assert total == 1
    assert items[0].id == second.id


def test_paginates_notifications(repository):

    for _ in range(5):
        create_notification(repository)

    items, total = repository.list_for_user(
        1, skip=2, limit=2,
    )

    assert total == 5
    assert len(items) == 2


def test_rollback_removes_uncommitted_notification(repository):

    create_notification(repository)

    repository.db.rollback()

    assert repository.unread_count(1) == 0