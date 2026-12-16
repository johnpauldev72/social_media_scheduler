import io
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from app.config import build_google_creds


class DriveService:
    def __init__(self, refresh_token: str):
        self.client = build("drive", "v3", credentials=build_google_creds(refresh_token))

    def list_json_files(self, folder_id: str, limit: int = 35) -> list[dict]:
        res = self.client.files().list(
            q=f"'{folder_id}' in parents and name contains '.json' and trashed=false",
            orderBy="createdTime asc",
            pageSize=limit,
            fields="files(id, name)",
        ).execute()
        return res.get("files", [])

    def find_file(self, folder_id: str, filename: str) -> dict | None:
        safe_name = filename.replace("'", "\\'")
        res = self.client.files().list(
            q=f"'{folder_id}' in parents and name='{safe_name}' and trashed=false",
            pageSize=1,
            fields="files(id, name)",
        ).execute()
        files = res.get("files", [])
        return files[0] if files else None

    def download(self, file_id: str, dest_path: str) -> str:
        request = self.client.files().get_media(fileId=file_id)
        with io.FileIO(dest_path, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return dest_path

    def move(self, file_id: str, from_folder: str, to_folder: str):
        self.client.files().update(
            fileId=file_id,
            addParents=to_folder,
            removeParents=from_folder,
            fields="id, parents",
        ).execute()

    def find_or_create_folder(self, folder_name: str, parent_id: str | None = None, create_if_missing: bool = True) -> str:
        safe_name = folder_name.replace("'", "\\'")
        query = f"mimeType='application/vnd.google-apps.folder' and name='{safe_name}' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"

        res = self.client.files().list(q=query, pageSize=1, fields="files(id, name)").execute()
        files = res.get("files", [])
        if files:
            return files[0]["id"]

        if not create_if_missing:
            raise FileNotFoundError(f"Folder not found in Google Drive: {folder_name}")

        metadata: dict = {
            "name": folder_name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if parent_id:
            metadata["parents"] = [parent_id]

        created = self.client.files().create(body=metadata, fields="id").execute()
        print(f"Created folder '{folder_name}' in Drive.")
        return created["id"]

    def list_subfolders(self, parent_id: str) -> list[dict]:
        query = f"mimeType='application/vnd.google-apps.folder' and '{parent_id}' in parents and trashed=false"
        res = self.client.files().list(q=query, pageSize=50, fields="files(id, name)").execute()
        return res.get("files", [])

    def make_public(self, file_id: str) -> str:
        self.client.permissions().create(
            fileId=file_id,
            body={"type": "anyone", "role": "reader"},
        ).execute()
        return f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"