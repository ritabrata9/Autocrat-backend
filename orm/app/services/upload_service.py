import os
import cloudinary
import cloudinary.uploader
from fastapi import HTTPException

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)


def upload_profile_pic(file, user_id: int) -> str:
    if not cloudinary.config().cloud_name:
        raise HTTPException(status_code=500, detail="Cloudinary is not configured")

    if hasattr(file, "seek"):
        file.seek(0)

    result = cloudinary.uploader.upload(
        file,
        folder="profile_pics",
        public_id=f"user_{user_id}",
        overwrite=True,
        transformation=[
            {
                "width": 200,
                "height": 200,
                "crop": "fill",
                "quality": "auto",
                "fetch_format": "auto",
            }
        ],
    )

    secure_url = result.get("secure_url")
    if not secure_url:
        raise HTTPException(
            status_code=502, detail="Cloudinary upload did not return a URL"
        )

    return secure_url