from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from PIL import Image

from sqlalchemy.exc import SQLAlchemyError

from backend.app.api import attachments

from backend.app.models.attachment import (
    ComplaintAttachment,
)


def image_bytes():
    output = BytesIO()

    Image.new(
        "RGB",
        (32, 32),
        "blue",
    ).save(
        output,
        format="PNG",
    )

    return output.getvalue()


@pytest.fixture
def attachment_context(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "CIVICAI_ATTACHMENT_STORAGE",
        str(tmp_path),
    )

    actor = SimpleNamespace(
        id=2,
        role="citizen",
        department_id=None,
        is_active=True,
    )

    complaint = SimpleNamespace(
        id=1,
        citizen_id=2,
        officer_id=3,
        department_id=1,
        status="pending",
    )

    db = MagicMock()

    db.get.return_value = complaint

    db.scalars.return_value.all.return_value = []

    app = FastAPI()

    app.include_router(
        attachments.router,
        prefix="/api/v1",
    )

    app.dependency_overrides[
        attachments.get_db
    ] = lambda: db

    app.dependency_overrides[
    attachments.get_current_user
] = lambda: actor

    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            db=db,
            actor=actor,
            complaint=complaint,
            storage=tmp_path,
        )


def upload_image(context):

    return context.client.post(
        "/api/v1/complaints/1/attachments",
        data={
            "kind": "complaint_evidence",
        },
        files={
            "file": (
                "evidence.png",
                image_bytes(),
                "image/png",
            ),
        },
    )


def test_citizen_uploads_image(
    attachment_context,
):
    context = attachment_context

    response = upload_image(context)

    assert response.status_code == 201

    data = response.json()

    assert data["complaint_id"] == 1
    assert data["uploaded_by"] == 2
    assert data["kind"] == "complaint_evidence"
    assert data["content_type"] == "image/png"

    path = (
        context.storage
        / f'{data["id"]}.img'
    )

    assert path.is_file()

    context.db.commit.assert_called_once()


def test_rejects_tiff_disguised_as_png(attachment_context):
    context = attachment_context
    output = BytesIO()
    Image.new("RGB", (32, 32), "blue").save(output, format="TIFF")

    response = context.client.post(
        "/api/v1/complaints/1/attachments",
        data={"kind": "complaint_evidence"},
        files={"file": ("evidence.png", output.getvalue(), "image/png")},
    )

    assert response.status_code == 415
    assert list(context.storage.iterdir()) == []
    context.db.add.assert_not_called()
    context.db.commit.assert_not_called()


def test_denies_other_citizen_upload(
    attachment_context,
):
    context = attachment_context

    context.actor.id = 99

    response = upload_image(context)

    assert response.status_code == 404

    assert list(
        context.storage.iterdir()
    ) == []

    context.db.commit.assert_not_called()


def test_lists_authorized_attachments(
    attachment_context,
):
    context = attachment_context

    context.db.scalars.return_value.all.return_value = [
        ComplaintAttachment(
            id=str(uuid4()),
            complaint_id=1,
            uploaded_by=2,
            kind="complaint_evidence",
            content_type="image/png",
            size_bytes=100,
            width=32,
            height=32,
            created_at=datetime.now(
                timezone.utc
            ),
        )
    ]

    response = context.client.get(
        "/api/v1/complaints/1/attachments"
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert (
        response.json()[0]["complaint_id"]
        == 1
    )


def test_downloads_authorized_image(
    attachment_context,
):
    context = attachment_context

    attachment_id = str(uuid4())

    data = image_bytes()

    path = (
        context.storage
        / f"{attachment_id}.img"
    )

    path.write_bytes(data)

    record = ComplaintAttachment(
        id=attachment_id,
        complaint_id=1,
        uploaded_by=2,
        kind="complaint_evidence",
        content_type="image/png",
        size_bytes=len(data),
        width=32,
        height=32,
        created_at=datetime.now(
            timezone.utc
        ),
    )

    context.db.get.side_effect = [
        context.complaint,
        record,
    ]

    response = context.client.get(
        "/api/v1/complaints/1/attachments/"
        f"{attachment_id}"
    )

    assert response.status_code == 200
    assert response.content == data

    assert (
        response.headers["content-type"]
        == "image/png"
    )

    assert (
        response.headers["cache-control"]
        == "private, no-store"
    )


def test_denies_cross_complaint_download(
    attachment_context,
):
    context = attachment_context

    attachment_id = str(uuid4())

    record = SimpleNamespace(
        id=attachment_id,
        complaint_id=99,
    )

    context.db.get.side_effect = [
        context.complaint,
        record,
    ]

    response = context.client.get(
        "/api/v1/complaints/1/attachments/"
        f"{attachment_id}"
    )

    assert response.status_code == 404


def test_cleans_storage_after_insert_failure(
    attachment_context,
):
    context = attachment_context

    context.db.flush.side_effect = (
        SQLAlchemyError("Test insert failure")
    )

    response = upload_image(context)

    assert response.status_code == 503

    assert list(
        context.storage.iterdir()
    ) == []

    context.db.rollback.assert_called_once()
    context.db.commit.assert_not_called()