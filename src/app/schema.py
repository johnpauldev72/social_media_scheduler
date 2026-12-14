from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class YouTubeConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    description: str = ""
    hashtags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    privacy_status: str = "public"
    category_id: str = "22"
    scheduled_time: str | None = None
    scheduled_publish_unix: int | None = None
    pinned_comment: str | None = None

    def is_future_schedule(self) -> bool:
        if not self.scheduled_time:
            return False
        dt = datetime.fromisoformat(self.scheduled_time)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt > datetime.now(timezone.utc)


class FacebookConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    caption: str | None = None
    description: str | None = None
    message: str | None = None
    scheduled_time: str | None = None
    scheduled_publish_unix: int | None = None
    pinned_comment: str | None = None
    first_comment: str | None = None

    def get_caption(self) -> str:
        return (self.caption or self.description or self.message or "").strip()

class PlatformsConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    youtube: YouTubeConfig | None = None
    facebook: FacebookConfig | None = None
    instagram: dict[str, Any] | None = None
    tiktok: dict[str, Any] | None = None


class PostMetadata(BaseModel):
    model_config = ConfigDict(extra="ignore")

    schema_version: str = "multi_platform_v3"
    brand: str
    filename: str
    thumbnail_name: str | None = None
    language: str = "English"
    title: str = ""
    topic: str = ""
    publish_mode: str = "immediate"
    timezone: str = "Asia/Manila"
    platforms: PlatformsConfig
