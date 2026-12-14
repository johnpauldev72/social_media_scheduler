import json
import os
import tempfile
import time

from googleapiclient.errors import HttpError

from app.adapters import get_adapters
from app.adapters.base import MediaBundle
from app.config import InitAppSettings
from app.metrics import log_event
from app.schema import PostMetadata
from app.services import DriveService


def main():

    drive = DriveService(InitAppSettings.GDRIVE_GOOGLE_REFRESH_TOKEN)

    root_id = drive.find_or_create_folder(InitAppSettings.QUEUE_ROOT_FOLDER,create_if_missing=False)
    posted_id = drive.find_or_create_folder(InitAppSettings.POSTED_FOLDER_NAME, parent_id=root_id, create_if_missing=True)

    # I-scan ang root folder + lahat ng subfolders sa loob (maliban sa Posted)
    folders_to_scan = [root_id]

    adapters = get_adapters(drive)
    tmp_dir = tempfile.gettempdir()
    quota_hit = False

    for folder_id in folders_to_scan:
        if quota_hit:
            break

        for jf in drive.list_json_files(folder_id):
            json_path = None
            video_path = None
            thumb_path = None

            try:
                json_path = drive.download(jf["id"], os.path.join(tmp_dir, jf["name"]))
                with open(json_path, "r", encoding="utf-8") as f:
                    meta = PostMetadata.model_validate(json.load(f))

                active = [a for a in adapters if a.can_handle(meta)]
                if not active:
                    print(f"Skipped {jf['name']} (walang matching adapter para sa '{meta.brand}').")
                    continue

                video_file = drive.find_file(folder_id, meta.filename)
                if not video_file:
                    print(f"Missing video in Drive: {meta.filename} (skipped)")
                    continue

                thumb_file = drive.find_file(folder_id, meta.thumbnail_name) if meta.thumbnail_name else None
                if any(a.requires_local_file for a in active):
                    video_path = drive.download(video_file["id"], os.path.join(tmp_dir, video_file["name"]))
                    if thumb_file:
                        thumb_path = drive.download(thumb_file["id"], os.path.join(tmp_dir, thumb_file["name"]))

                media = MediaBundle(
                    video_file_id=video_file["id"],
                    video_path=video_path,
                    thumb_path=thumb_path,
                )

                for adapter in active:
                    adapter.publish(media, meta)
                    log_event(
                        brand=meta.brand,
                        platform=adapter.platform_name,
                        title=meta.title or meta.filename,
                        status="success",
                        detail=str(meta.publish_mode or "Published"),
                    )

                # Move lang sa Posted kapag successful lahat ng active adapters
                drive.move(jf["id"], folder_id, posted_id)
                drive.move(video_file["id"], folder_id, posted_id)
                if thumb_file:
                    drive.move(thumb_file["id"], folder_id, posted_id)
                print(f"[{meta.brand}] Done! Moved files to '{InitAppSettings.POSTED_FOLDER_NAME}'.")
                time.sleep(35)
            except HttpError as e:
                if "quotaExceeded" in str(e):
                    print("YouTube daily quota reached. Itutuloy ang natirang queue sa next run.")
                    quota_hit = True
                    break
                print(f"API error on {jf['name']}: {e}")

            except Exception as e:
                log_event(
                    brand=meta.brand if "meta" in locals() else "Unknown",
                    platform="pipeline",
                    title=jf["name"],
                    status="failed",
                    detail=str(e)[:120],
                )
                print(f"Error processing {jf['name']}: {e}")
            finally:
                for path in (json_path, video_path, thumb_path):
                    if path and os.path.exists(path):
                        os.remove(path)


if __name__ == '__main__':
    main()
