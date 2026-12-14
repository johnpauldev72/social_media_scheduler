import os
import time
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from app.adapters.base import PublisherAdapter, MediaBundle
from app.config import get_yt_token_for_brand, build_google_creds
from app.schema import PostMetadata


class YouTubeAdapter(PublisherAdapter):
    platform_name = "youtube"
    requires_local_file = True

    def can_handle(self, meta: PostMetadata) -> bool:
        return bool(meta.platforms.youtube and get_yt_token_for_brand(meta.brand))

    def publish(self, media: MediaBundle, meta: PostMetadata) -> str | None:
        yt = meta.platforms.youtube
        token = get_yt_token_for_brand(meta.brand)
        if not yt or not token or not media.video_path:
            return None

        client = build("youtube", "v3", credentials=build_google_creds(token))

        status: dict = {"selfDeclaredMadeForKids": False}
        if meta.publish_mode == "scheduled" and yt.is_future_schedule():
            status["privacyStatus"] = "private"
            status["publishAt"] = yt.scheduled_time
        else:
            status["privacyStatus"] = "public" if meta.publish_mode == "scheduled" else yt.privacy_status

        body = {
            "snippet": {
                "title": yt.title[:100],
                "description": yt.description,
                "tags": yt.tags,
                "categoryId": str(yt.category_id),
                "defaultLanguage": "en",  # Language ng title at description
                "defaultAudioLanguage": "en",
            },
            "status": status,
        }

        res = client.videos().insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(media.video_path, chunksize=-1, resumable=True),
        ).execute()

        video_id = res["id"]
        print(f"[YouTube | {meta.brand}] Uploaded: https://youtu.be/{video_id} ({status['privacyStatus']})")

        self._upload_thumbnail(client, video_id, media.thumb_path)
        self._post_comment(client, video_id, yt.pinned_comment, status["privacyStatus"])
        return video_id

    def _upload_thumbnail(self, client, video_id: str, thumb_path: str | None):
        if not (thumb_path and os.path.exists(thumb_path)):
            return
        try:
            client.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumb_path)).execute()
            print("[YouTube] Custom thumbnail uploaded!")
        except HttpError as e:
            print(f"[YouTube] Thumbnail skipped: {e}")

    def _post_comment(self, client, video_id: str, comment_text: str | None, privacy_status: str):
        text = (comment_text or "").strip()
        if not text:
            return
        if privacy_status == "private":
            print("[YouTube] Comment skipped (hindi pinapayagan ng API habang private/scheduled pa).")
            return
        try:
            time.sleep(5)
            client.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {"snippet": {"textOriginal": text}},
                    }
                },
            ).execute()
            print("[YouTube] Comment posted!")
        except HttpError as e:
            print(f"[YouTube] Comment skipped: {e}")
