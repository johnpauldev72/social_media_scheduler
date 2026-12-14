from app.adapters.base import PublisherAdapter
from app.adapters.facebook import FacebookWebhookAdapter
from app.adapters.youtube import YouTubeAdapter
from app.services import DriveService


def get_adapters(drive: DriveService) -> list[PublisherAdapter]:
    return [
        YouTubeAdapter(),
        FacebookWebhookAdapter(drive),
    ]
