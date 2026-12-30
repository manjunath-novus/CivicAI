import os
import warnings

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError


MAX_UPLOAD_BYTES = 5 * 1024 * 1024

MAX_IMAGE_WIDTH = 4096
MAX_IMAGE_HEIGHT = 4096

SUPPORTED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}

DEFAULT_STORAGE_ROOT = (
    Path(__file__).resolve().parents[3]
    / "storage"
    / "complaint_attachments"
)


@dataclass(frozen=True)
class ValidatedImage:
    data: bytes
    content_type: str
    width: int
    height: int

    @property
    def size_bytes(self) -> int:
        return len(self.data)


def validate_image(
    uploaded_file: BinaryIO,
) -> ValidatedImage:

    raw = uploaded_file.read(
        MAX_UPLOAD_BYTES + 1
    )

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="Image file is empty.",
        )

    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Image must not exceed 5 MiB.",
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning,
            )

            with Image.open(
                BytesIO(raw),
                formats=list(SUPPORTED_FORMATS),
            ) as image:

                image_format = image.format

                if image_format not in SUPPORTED_FORMATS:
                    raise HTTPException(
                        status_code=415,
                        detail="Unsupported image format.",
                    )

                width, height = image.size

                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_IMAGE_WIDTH
                    or height > MAX_IMAGE_HEIGHT
                ):
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "Image dimensions must not "
                            "exceed 4096 x 4096 pixels."
                        ),
                    )

                if getattr(image, "n_frames", 1) != 1:
                    raise HTTPException(
                        status_code=415,
                        detail=(
                            "Animated images are not supported."
                        ),
                    )

                image.verify()

            with Image.open(
                BytesIO(raw),
                formats=[image_format],
            ) as image:

                image.load()

                oriented = ImageOps.exif_transpose(
                    image
                )

                if image_format == "JPEG":
                    mode = "RGB"
                else:
                    mode = "RGBA"

                converted = oriented.convert(mode)

                # Create a fresh image without carrying
                # source metadata into the stored file.
                clean = Image.new(
                    mode,
                    converted.size,
                )

                clean.paste(converted)

                output = BytesIO()

                options = {}

                if image_format == "JPEG":
                    options = {
                        "quality": 85,
                        "optimize": True,
                    }

                elif image_format == "WEBP":
                    options = {
                        "quality": 85,
                    }

                clean.save(
                    output,
                    format=image_format,
                    **options,
                )

                normalized = output.getvalue()

                if len(normalized) > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "Processed image exceeds 5 MiB."
                        ),
                    )

                return ValidatedImage(
                    data=normalized,
                    content_type=SUPPORTED_FORMATS[
                        image_format
                    ],
                    width=clean.width,
                    height=clean.height,
                )

    except HTTPException:
        raise

    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise HTTPException(
            status_code=413,
            detail="Image dimensions are too large.",
        ) from exc

    except UnidentifiedImageError as exc:
        raise HTTPException(
            status_code=415,
            detail=(
                "Only valid JPEG, PNG and WebP "
                "images are supported."
            ),
        ) from exc

    except (
        OSError,
        SyntaxError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image.",
        ) from exc


def storage_root() -> Path:
    configured = os.getenv(
        "CIVICAI_ATTACHMENT_STORAGE"
    )

    if configured:
        return Path(configured).resolve()

    return DEFAULT_STORAGE_ROOT.resolve()


def attachment_path(
    attachment_id: str,
) -> Path:

    canonical_id = str(
        UUID(attachment_id)
    )

    return (
        storage_root()
        / f"{canonical_id}.img"
    )


def save_image(
    attachment_id: str,
    image: ValidatedImage,
) -> Path:

    root = storage_root()

    root.mkdir(
        mode=0o700,
        parents=True,
        exist_ok=True,
    )

    path = attachment_path(
        attachment_id
    )

    created = False

    try:
        # Create new evidence with owner-only permissions on POSIX.
        # Exclusive creation still prevents overwriting an existing file.
        with open(
            path,
            "xb",
            opener=lambda name, flags: os.open(name, flags, 0o600),
        ) as file:
            created = True
            file.write(image.data)

        return path

    except OSError:
        if created:
            path.unlink(missing_ok=True)

        raise


def remove_image(
    attachment_id: str,
) -> None:

    attachment_path(
        attachment_id
    ).unlink(
        missing_ok=True
    )