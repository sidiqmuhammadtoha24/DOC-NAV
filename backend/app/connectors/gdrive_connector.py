import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from app.config import GOOGLE_CREDENTIALS_PATH, GOOGLE_DRIVE_FOLDER_ID

# Scopes required for reading Google Drive
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

# Token file to store user's access and refresh tokens
TOKEN_PATH = Path(__file__).parent.parent.parent / 'token.json'


def get_gdrive_service():
    """
    Get authenticated Google Drive service.
    First time will open browser for OAuth consent.
    """
    creds = None

    # Load existing token
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    # If no valid credentials, do OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not Path(GOOGLE_CREDENTIALS_PATH).exists():
                raise FileNotFoundError(
                    f"Google credentials not found at {GOOGLE_CREDENTIALS_PATH}. "
                    "Please download from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                GOOGLE_CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save token for next run
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())

    return build('drive', 'v3', credentials=creds)


def scan_gdrive_folder(folder_id: str = None, folder_path: str = "") -> List[Dict[str, Any]]:
    """
    Scan Google Drive folder recursively and return list of document metadata.
    """
    folder_id = folder_id or GOOGLE_DRIVE_FOLDER_ID
    if not folder_id:
        print("No Google Drive folder ID configured")
        return []

    try:
        service = get_gdrive_service()
    except FileNotFoundError as e:
        print(f"Google Drive not configured: {e}")
        return []
    except Exception as e:
        print(f"Error connecting to Google Drive: {e}")
        return []

    documents = []

    def scan_folder(fid: str, path: str):
        """Recursively scan folder"""
        query = f"'{fid}' in parents and trashed = false"

        try:
            results = service.files().list(
                q=query,
                pageSize=1000,
                fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, webViewLink)"
            ).execute()

            items = results.get('files', [])

            for item in items:
                mime_type = item.get('mimeType', '')

                # If it's a folder, recurse into it
                if mime_type == 'application/vnd.google-apps.folder':
                    new_path = f"{path}/{item['name']}" if path else item['name']
                    scan_folder(item['id'], new_path)
                else:
                    # It's a file
                    extension = get_extension_from_mime(mime_type, item['name'])

                    doc = {
                        'name': item['name'],
                        'source': 'gdrive',
                        'gdrive_id': item['id'],
                        'gdrive_url': item.get('webViewLink', f"https://drive.google.com/file/d/{item['id']}/view"),
                        'folder_path': path,
                        'file_extension': extension,
                        'mime_type': mime_type,
                        'file_size': int(item.get('size', 0)),
                        'source_modified_at': parse_gdrive_datetime(item.get('modifiedTime')),
                    }
                    documents.append(doc)

        except Exception as e:
            print(f"Error scanning folder {fid}: {e}")

    scan_folder(folder_id, folder_path)
    return documents


def get_extension_from_mime(mime_type: str, filename: str) -> str:
    """Get file extension from MIME type or filename"""
    # First try to get from filename
    if '.' in filename:
        return '.' + filename.rsplit('.', 1)[-1].lower()

    # Google Docs types
    google_mime_map = {
        'application/vnd.google-apps.document': '.gdoc',
        'application/vnd.google-apps.spreadsheet': '.gsheet',
        'application/vnd.google-apps.presentation': '.gslides',
        'application/vnd.google-apps.form': '.gform',
    }

    return google_mime_map.get(mime_type, '')


def parse_gdrive_datetime(dt_string: Optional[str]) -> Optional[datetime]:
    """Parse Google Drive datetime string"""
    if not dt_string:
        return None
    try:
        # Format: 2024-01-15T10:30:00.000Z
        return datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
    except Exception:
        return None


def get_gdrive_folder_tree(folder_id: str = None, folder_name: str = "Google Drive") -> Dict[str, Any]:
    """
    Get Google Drive folder structure as a tree
    """
    folder_id = folder_id or GOOGLE_DRIVE_FOLDER_ID
    if not folder_id:
        return {"name": folder_name, "type": "folder", "source": "gdrive", "children": []}

    try:
        service = get_gdrive_service()
    except Exception as e:
        print(f"Error connecting to Google Drive: {e}")
        return {"name": folder_name, "type": "folder", "source": "gdrive", "children": [], "error": str(e)}

    def build_tree(fid: str, name: str) -> Dict[str, Any]:
        query = f"'{fid}' in parents and trashed = false"

        try:
            results = service.files().list(
                q=query,
                pageSize=1000,
                fields="files(id, name, mimeType, webViewLink)"
            ).execute()

            items = results.get('files', [])
            children = []

            for item in items:
                mime_type = item.get('mimeType', '')

                if mime_type == 'application/vnd.google-apps.folder':
                    children.append(build_tree(item['id'], item['name']))
                else:
                    children.append({
                        "name": item['name'],
                        "type": "file",
                        "source": "gdrive",
                        "gdrive_id": item['id'],
                        "url": item.get('webViewLink', f"https://drive.google.com/file/d/{item['id']}/view"),
                        "extension": get_extension_from_mime(mime_type, item['name'])
                    })

            return {
                "name": name,
                "type": "folder",
                "source": "gdrive",
                "gdrive_id": fid,
                "children": sorted(children, key=lambda x: (x['type'] == 'file', x['name']))
            }

        except Exception as e:
            return {"name": name, "type": "folder", "source": "gdrive", "children": [], "error": str(e)}

    return build_tree(folder_id, folder_name)
