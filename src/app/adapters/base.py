from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schema import PostMetadata


@dataclass
class MediaBundle:
    video_file_id: str
    video_path: str | None = None
    thumb_path: str | None = None


class PublisherAdapter(ABC):
    platform_name: str
    requires_local_file: bool = True  # False para sa URL-only adapters (hal. FB webhook)

    @abstractmethod
    def can_handle(self, meta: PostMetadata) -> bool:
        """Return True kung dapat i-process ng adapter na ito ang JSON."""
        ...

    @abstractmethod
    def publish(self, media: MediaBundle, meta: PostMetadata) -> str | None:
        """I-publish ang content at i-return ang published ID o URL."""
        ...
