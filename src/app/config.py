from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from pydantic_settings import BaseSettings

load_dotenv()  # Pang-local testing; sa GitHub Actions, galing sa Secrets ang env vars

class AppSettings(BaseSettings):
    CLIENT_SECRET_FILEPATH : Path = Path(__file__).parent.parent.parent.resolve()

    GDRIVE_GOOGLE_REFRESH_TOKEN : str
    GOOGLE_CLIENT_SECRET :str
    GOOGLE_CLIENT_ID : str
    QUITE_MARGIN_GOOGLE_REFRESH_TOKEN:str
    BLCKPSYCH_YOUTUBE_GOOGLE_REFRESH_TOKEN: str
    QUEUE_ROOT_FOLDER : str = "Auto_Post_Queue"
    POSTED_FOLDER_NAME : str  = "Posted"
    MAKE_WEBHOOK_URL :str

    METRIC_PATH : Path = Path(__file__).parent.parent.parent.resolve()



import os
from dotenv import load_dotenv

load_dotenv()

# Keyword matching (case-insensitive): basta nasa loob ng "brand" string, pasok na


InitAppSettings = AppSettings()

#minamatch ko lang yung brand name doon sa refresh token ko.
BRAND_KEYWORD_TO_YT_SECRET = {
    "Quiet Margin": "QUITE_MARGIN_GOOGLE_REFRESH_TOKEN",
    "BlckPsych": "BLCKPSYCH_YOUTUBE_GOOGLE_REFRESH_TOKEN",
}


def get_env(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        raise RuntimeError(f"Missing required environment variable: {key}")
    return val

def get_yt_token_for_brand(brand: str) -> str | None:
    brand_lower = brand.lower()
    for keyword, secret_name in BRAND_KEYWORD_TO_YT_SECRET.items():
        if keyword.lower() in brand_lower:
            return get_env(secret_name)
    return None


def build_google_creds(refresh_token: str) -> Credentials:
    return Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=get_env("GOOGLE_CLIENT_ID"),
        client_secret=get_env("GOOGLE_CLIENT_SECRET"),
    )
def get_scheduled_unix(self) -> int | None:
        if self.scheduled_publish_unix:
            return int(self.scheduled_publish_unix)
        if not self.scheduled_time:
            return None
        dt = datetime.fromisoformat(self.scheduled_time)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())

