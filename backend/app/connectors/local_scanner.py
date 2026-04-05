import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from app.config import LOCAL_DOCS_PATH


SUPPORTED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
    '.txt', '.csv', '.json', '.xml', '.md', '.png', '.jpg', '.jpeg', '.zip'
}


def get_mime_type(extension: str) -> str:
    """Get MIME type from file extension"""
    mime_map = {
        '.pdf': 'application/pdf',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.xls': 'application/vnd.ms-excel',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.ppt': 'application/vnd.ms-powerpoint',
        '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        '.txt': 'text/plain',
        '.csv': 'text/csv',
        '.json': 'application/json',
        '.xml': 'application/xml',
        '.md': 'text/markdown',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.zip': 'application/zip',
    }
    return mime_map.get(extension.lower(), 'application/octet-stream')


def scan_local_folder(base_path: str = None) -> List[Dict[str, Any]]:
    """
    Scan local folder and return list of document metadata
    """
    base_path = base_path or LOCAL_DOCS_PATH
    base_path = Path(base_path)

    if not base_path.exists():
        print(f"Creating folder: {base_path}")
        base_path.mkdir(parents=True, exist_ok=True)
        return []

    documents = []

    for root, dirs, files in os.walk(base_path):
        # Skip hidden folders
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        for filename in files:
            # Skip hidden files
            if filename.startswith('.'):
                continue

            file_path = Path(root) / filename
            extension = file_path.suffix.lower()

            # Only process supported file types
            if extension not in SUPPORTED_EXTENSIONS:
                continue

            try:
                stat = file_path.stat()
                relative_path = file_path.relative_to(base_path)
                folder_path = str(relative_path.parent) if relative_path.parent != Path('.') else ''

                doc = {
                    'name': filename,
                    'source': 'local',
                    'local_path': str(file_path),
                    'folder_path': folder_path,
                    'file_extension': extension,
                    'mime_type': get_mime_type(extension),
                    'file_size': stat.st_size,
                    'source_modified_at': datetime.fromtimestamp(stat.st_mtime),
                }
                documents.append(doc)

            except Exception as e:
                print(f"Error processing {file_path}: {e}")
                continue

    return documents


def get_folder_tree(base_path: str = None) -> Dict[str, Any]:
    """
    Get folder structure as a tree
    """
    base_path = base_path or LOCAL_DOCS_PATH
    base_path = Path(base_path)

    if not base_path.exists():
        return {"name": base_path.name, "type": "folder", "children": []}

    def build_tree(path: Path) -> Dict[str, Any]:
        if path.is_file():
            return {
                "name": path.name,
                "type": "file",
                "path": str(path),
                "extension": path.suffix.lower()
            }

        children = []
        try:
            for item in sorted(path.iterdir()):
                if item.name.startswith('.'):
                    continue
                if item.is_dir() or item.suffix.lower() in SUPPORTED_EXTENSIONS:
                    children.append(build_tree(item))
        except PermissionError:
            pass

        return {
            "name": path.name,
            "type": "folder",
            "path": str(path),
            "children": children
        }

    return build_tree(base_path)
