import os
import time

import requests

from app.adapters import PublisherAdapter
from app.adapters.base import MediaBundle
from app.config import InitAppSettings
from app.schema import PostMetadata
from app.services import DriveService


class FacebookWebhookAdapter(PublisherAdapter):
    platform_name = "facebook"
    requires_local_file = False  # URL-only: hindi na kailangang i-download ang .mp4

    def __init__(self, drive: DriveService):
        self.drive = drive

    def can_handle(self, meta: PostMetadata) -> bool:
        return bool(meta.platforms.facebook and InitAppSettings.MAKE_WEBHOOK_URL)

    def publish(self, media: MediaBundle, meta: PostMetadata) -> str | None:
        fb = meta.platforms.facebook
        webhook_url = InitAppSettings.MAKE_WEBHOOK_URL
        if not fb or not webhook_url:
            return None

        # Gawing public-readable ang file sa Drive para makuha ng Facebook via URL
        video_url = self.drive.make_public(media.video_file_id)

        payload = {
            "brand": meta.brand,
            "title":meta.title,
            "filename": meta.filename,
            "file_id": media.video_file_id,
            "video_url": video_url,
            "caption": fb.get_caption(),
            "publish_mode": meta.publish_mode,
            "scheduled_time": fb.scheduled_time,
            "scheduled_publish_unix": fb.scheduled_publish_unix,
            "first_comment": (fb.first_comment or fb.pinned_comment or "").strip(),
        }

        res = requests.post(webhook_url, json=payload, timeout=30)
        res.raise_for_status()

        print(f"[Facebook | {meta.brand}] Sent URL-only webhook to Make.com!")
        return video_url
