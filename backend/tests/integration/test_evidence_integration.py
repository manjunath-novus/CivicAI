from io import BytesIO

from PIL import Image

from .conftest import API


def create_test_image() -> bytes:

    buffer = BytesIO()

    image = Image.new(
        "RGB",
        (32, 32),
        color=(30, 120, 140),
    )

    image.save(
        buffer,
        format="PNG",
    )

    return buffer.getvalue()


def upload_evidence(
    client,
    actor,
    complaint_id,
):

    response = client.post(
        f"{API}/complaints/"
        f"{complaint_id}/attachments",

        headers=actor.headers,

        files={
            "file": (
                "test-evidence.png",
                create_test_image(),
                "image/png",
            ),
        },

        data={
            "kind": "complaint_evidence",
        },
    )

    assert response.status_code in (200, 201), (
        response.text
    )

    return response.json()


def test_citizen_can_upload_and_retrieve_evidence(
    client,
    actors,
    registered_complaint,
    tmp_path,
):

    complaint_id = registered_complaint["id"]

    citizen = actors["citizen"]

    attachment = upload_evidence(
        client,
        citizen,
        complaint_id,
    )

    attachment_id = attachment["id"]

    assert attachment["complaint_id"] == complaint_id

    assert attachment["content_type"] == "image/png"

    assert attachment["width"] == 32

    assert attachment["height"] == 32

    files = list(
        (tmp_path / "attachments").rglob("*.img")
    )

    assert len(files) == 1

    response = client.get(
        f"{API}/complaints/"
        f"{complaint_id}/attachments/"
        f"{attachment_id}",

        headers=citizen.headers,
    )

    assert response.status_code == 200

    assert response.headers[
        "content-type"
    ].startswith("image/png")

    assert "no-store" in response.headers.get(
        "cache-control",
        "",
    )

    with Image.open(
        BytesIO(response.content)
    ) as image:

        assert image.size == (32, 32)

        image.verify()


def test_other_citizen_cannot_download_evidence(
    client,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    attachment = upload_evidence(
        client,
        actors["citizen"],
        complaint_id,
    )

    response = client.get(
        f"{API}/complaints/"
        f"{complaint_id}/attachments/"
        f"{attachment['id']}",

        headers=actors["other_citizen"].headers,
    )

    assert response.status_code == 404


def test_invalid_image_does_not_create_attachment(
    client,
    actors,
    registered_complaint,
    tmp_path,
):

    complaint_id = registered_complaint["id"]

    headers = actors["citizen"].headers

    response = client.post(
        f"{API}/complaints/"
        f"{complaint_id}/attachments",

        headers=headers,

        files={
            "file": (
                "invalid.png",
                b"This is not an image",
                "image/png",
            ),
        },

        data={
            "kind": "complaint_evidence",
        },
    )

    assert response.status_code in (400, 415)

    attachments = client.get(
        f"{API}/complaints/"
        f"{complaint_id}/attachments",

        headers=headers,
    )

    assert attachments.status_code == 200

    assert attachments.json() == []

    files = list(
        (tmp_path / "attachments").rglob("*.img")
    )

    assert files == []