import os
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_PIL_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_AVATAR_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_profile_image(uploaded_file):
    if not uploaded_file:
        return

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            'Unsupported image format. Please upload a JPG, PNG, or WEBP file.'
        )

    if uploaded_file.size > MAX_AVATAR_SIZE_BYTES:
        size_mb = uploaded_file.size / (1024 * 1024)
        raise ValidationError(
            f'Image file is too large ({size_mb:.1f} MB). Maximum allowed size is 2 MB.'
        )

    pos = uploaded_file.tell()
    try:
        img = Image.open(uploaded_file)
        img.verify()
        if img.format not in ALLOWED_PIL_FORMATS:
            raise ValidationError('Uploaded file must be a valid JPG, PNG, or WEBP image.')
    except (UnidentifiedImageError, OSError):
        raise ValidationError('The uploaded file does not appear to be a valid image.')
    finally:
        uploaded_file.seek(pos)
