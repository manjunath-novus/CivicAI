from io import BytesIO
from uuid import uuid4

import pytest

from fastapi import HTTPException
from PIL import Image, PngImagePlugin

from backend.app.services.image_storage import (
    MAX_UPLOAD_BYTES,
    attachment_path,
    remove_image,
    save_image,
    validate_image,
)


def make_image(
    image_format="PNG",
    size=(64, 64),
):
    output = BytesIO()

    Image.new(
        "RGB",
        size,
        "green",
    ).save(
        output,
        format=image_format,
    )

    output.seek(0)

    return output


@pytest.mark.parametrize(
    "image_format,content_type",
    [
        ("JPEG", "image/jpeg"),
        ("PNG", "image/png"),
        ("WEBP", "image/webp"),
    ],
)
def test_accepts_supported_images(
    image_format,
    content_type,
):
    image = validate_image(
        make_image(image_format)
    )

    assert image.content_type == content_type
    assert image.width == 64
    assert image.height == 64
    assert image.size_bytes > 0


@pytest.mark.parametrize(
    "data,expected_status",
    [
        (b"", 400),
        (b"not an image", 415),
    ],
)
def test_rejects_invalid_images(
    data,
    expected_status,
):
    with pytest.raises(HTTPException) as exc:
        validate_image(
            BytesIO(data)
        )

    assert exc.value.status_code == expected_status


def test_rejects_oversized_upload():

    data = BytesIO(
        b"x" * (MAX_UPLOAD_BYTES + 1)
    )

    with pytest.raises(HTTPException) as exc:
        validate_image(data)

    assert exc.value.status_code == 413


def test_rejects_oversized_dimensions():

    image = make_image(
        size=(4097, 10)
    )

    with pytest.raises(HTTPException) as exc:
        validate_image(image)

    assert exc.value.status_code == 413


def test_rejects_animated_images():

    output = BytesIO()

    first = Image.new(
        "RGB",
        (32, 32),
        "red",
    )

    second = Image.new(
        "RGB",
        (32, 32),
        "blue",
    )

    first.save(
        output,
        format="PNG",
        save_all=True,
        append_images=[second],
        duration=100,
        loop=0,
    )

    output.seek(0)

    with pytest.raises(HTTPException) as exc:
        validate_image(output)

    assert exc.value.status_code == 415


def test_removes_source_metadata():

    output = BytesIO()

    metadata = PngImagePlugin.PngInfo()

    metadata.add_text(
        "private_note",
        "Sensitive test metadata",
    )

    Image.new(
        "RGB",
        (32, 32),
    ).save(
        output,
        format="PNG",
        pnginfo=metadata,
    )

    output.seek(0)

    validated = validate_image(
        output
    )

    with Image.open(
        BytesIO(validated.data)
    ) as result:

        assert "private_note" not in result.info
        assert not result.getexif()


def test_stores_and_removes_image(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "CIVICAI_ATTACHMENT_STORAGE",
        str(tmp_path),
    )

    attachment_id = str(uuid4())

    validated = validate_image(
        make_image()
    )

    path = save_image(
        attachment_id,
        validated,
    )

    assert path.parent == tmp_path
    assert path.is_file()
    assert path.read_bytes() == validated.data

    with pytest.raises(FileExistsError):
        save_image(
            attachment_id,
            validated,
        )

    assert path.read_bytes() == validated.data

    remove_image(attachment_id)

    assert not path.exists()


def test_rejects_path_traversal():

    with pytest.raises(ValueError):
        attachment_path(
            "../../outside"
        )