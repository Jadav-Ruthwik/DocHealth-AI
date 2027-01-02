"""Authenticated profile preferences (name and small sanitized avatar)."""
import base64
from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.models import AppUser, UserProfile

MAX_AVATAR_BYTES = 2 * 1024 * 1024
MAX_IMAGE_PIXELS = 12_000_000


def profile_dict(user: AppUser):
    profile = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "display_name": profile.display_name if profile else "",
        "avatar_url": profile.avatar_data if profile else None,
    }


def ensure_profile(db: Session, user: AppUser) -> UserProfile:
    if user.profile is None:
        profile = UserProfile(user_id=user.id, display_name="")
        db.add(profile)
        db.flush()
        return profile
    return user.profile


def update_name(db: Session, user: AppUser, display_name: str):
    profile = ensure_profile(db, user)
    profile.display_name = display_name.strip()
    db.commit()
    db.refresh(user)
    return profile_dict(user)


def _clean_image(raw: bytes):
    if len(raw) > MAX_AVATAR_BYTES:
        raise HTTPException(413, "Profile image must be 2 MB or smaller.")
    if not raw:
        raise HTTPException(400, "Choose a profile image.")
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format not in ("JPEG", "PNG", "WEBP"):
                raise HTTPException(400, "Use a JPG, PNG or WebP profile image.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise HTTPException(413, "Image resolution is too large.")
            image = ImageOps.exif_transpose(image)
            image.thumbnail((256, 256), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
                mask = image.convert("RGBA")
                canvas.paste(mask.convert("RGB"), mask=mask.getchannel("A"))
            else:
                canvas.paste(image.convert("RGB"))
            output = BytesIO()
            canvas.save(output, format="JPEG", quality=80, optimize=True)
            return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "Could not read this image. Choose JPG, PNG or WebP.")


def update_avatar(db: Session, user: AppUser, raw: bytes):
    avatar = _clean_image(raw)
    profile = ensure_profile(db, user)
    profile.avatar_data = avatar
    db.commit()
    db.refresh(user)
    return profile_dict(user)


def remove_avatar(db: Session, user: AppUser):
    if user.profile is not None:
        user.profile.avatar_data = None
        db.commit()
        db.refresh(user)
    return profile_dict(user)
