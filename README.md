# Multi-Platform Content Auto-Poster (YouTube + Facebook)

A zero-cost, serverless social media publishing pipeline that turns **Google Drive** into a scheduled content queue for multiple **YouTube channels** and **Facebook Pages**—running 24/7 on **GitHub Actions** with zero paid VPS and near-zero Make.com data transfer.

## Why This Architecture?
Free automation platforms (like Make.com) enforce strict monthly data-transfer caps (~512 MB/month) that break after just a few video uploads, while self-hosting n8n on free cloud tiers hits sleep timers or credit-card walls.

This pipeline solves both problems:
- **YouTube Uploads & Scheduling:** Handled directly by Python on GitHub Actions using the YouTube Data API v3 (supports multiple channels from a single Google Cloud OAuth client, custom thumbnails, default language, native `publishAt` scheduling, and first comments).
- **Facebook Reels / Videos (0 MB Make.com Download):** Generates a public Google Drive direct-download URL and triggers a **Make.com Custom Webhook** with URL-only metadata (~5 KB per post). Make.com publishes via `file_url` using its verified Meta integration and returns a `200 OK` Webhook Response before Python moves the files to `Posted/`.
- **Adapter + Registry Pattern:** Adding Instagram, TikTok, or new brands requires only a new adapter class without modifying the core orchestrator.
- **Dynamic Drive Queue & Batch Safety:** Automatically discovers `Auto_Post_Queue` subfolders and creates `Posted/`, skips local `.mp4` downloads on Facebook-only posts (`requires_local_file = False`), handles YouTube's daily `quotaExceeded` gracefully without losing queued files, and cleans up `/tmp` after every item.

## Workflow Overview

```text
Google Drive (Auto_Post_Queue/*.json + .mp4 + .jpg)
        │
        ▼
GitHub Actions (Cron) ──▶ src/app/autopost.py (Pydantic v3 Schema + Brand Router)
        ├──▶ YouTubeAdapter ──────────▶ YouTube Data API v3 (Channel 1 / Channel 2)
        └──▶ FacebookWebhookAdapter ──▶ Google Drive Public URL (~5 KB JSON Webhook)
                                              │
                                              ▼
                                        Make.com Router ──▶ Facebook Pages API (file_url)
                                              │
                                              ▼ (200 OK Webhook Response)
                                        Move Drive files (.json, .mp4, .jpg) to Posted/
```

## Project Structure

```text
├── .github/workflows/autopost.yml   # Scheduled & manual GitHub Actions workflow
├── make/blueprint.json              # Exported Make.com URL-only Facebook scenario
├── src/app/
│   ├── adapters/
│   │   ├── __init__.py              # Adapter registry
│   │   ├── base.py                  # PublisherAdapter ABC & MediaBundle
│   │   ├── youtube.py               # Multi-channel YouTube uploader
│   │   └── facebook.py              # URL-only Make.com webhook adapter
│   ├── autopost.py                  # Main batch-safe orchestrator
│   ├── config.py                    # Settings & keyword-based brand routing
│   ├── schema.py                    # Pydantic models (multi_platform_v3)
│   └── services.py                  # Google Drive API service
├── .env.example
└── requirements.txt
```

## Quick Setup (For Forkers)

### 1. Clone & Install
```bash
git clone [https://github.com/](https://github.com/)<your-username>/<your-repo>.git
cd <your-repo>
cp .env.example .env
uv sync   # or: pip install -r requirements.txt
```

### 2. Google Cloud OAuth (Drive + YouTube)
1. Create a project in [Google Cloud Console](https://console.cloud.google.com/) and enable **Google Drive API** and **YouTube Data API v3**.
2. Under **Google Auth Platform → Audience**, publish the app to **In Production** (prevents 7-day refresh token expiration).
3. Create a **Desktop App** OAuth Client ID, download `client_secret.json`, and generate refresh tokens for your Drive and YouTube accounts using the `drive` and `youtube.force-ssl` scopes.

### 3. Make.com Blueprint (Facebook)
1. Create a free account on [Make.com](https://www.make.com/).
2. Create a new scenario → click `...` (More) → **Import Blueprint** → upload `make/blueprint.json`.
3. Connect your Facebook Pages, replace `<PAGE_ID>` in each `Make an API Call` module (`POST /<PAGE_ID>/videos` with `file_url` and `description`), enable **Sequential processing**, and turn the scenario **ON**.
4. Copy the Custom Webhook URL into `MAKE_WEBHOOK_URL`.

### 4. Configure GitHub Secrets & Deploy
Go to **Repo Settings → Secrets and variables → Actions** and add every key from `.env.example`.
Test immediately via **Actions → Auto Post → Run workflow**.

## Metadata JSON Format (`multi_platform_v3`)
Drop a `.json` file alongside its `.mp4` (and optional `.jpg` thumbnail) inside `Auto_Post_Queue/` in Google Drive:

```json
{
  "schema_version": "multi_platform_v3",
  "brand": "Your Brand Keyword",
  "filename": "sample_video.mp4",
  "thumbnail_name": "sample_video.jpg",
  "language": "English",
  "publish_mode": "scheduled",
  "platforms": {
    "youtube": {
      "title": "Sample Video Title",
      "description": "Video description here...",
      "tags": ["tag1", "tag2"],
      "category_id": "27",
      "scheduled_time": "2026-12-20T18:00:00+08:00",
      "pinned_comment": "First comment text"
    },
    "facebook": {
      "caption": "Facebook Reel caption here...",
      "scheduled_time": "2026-12-20T18:00:00+08:00"
    }
  }
}
```
