from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models.document import Document, SourceType, Tag, DocumentTag
from app.models.framework import Framework, Domain, Control
from app.connectors.local_scanner import scan_local_folder, get_folder_tree
from app.connectors.gdrive_connector import scan_gdrive_folder, get_gdrive_folder_tree
from app.config import LOCAL_DOCS_PATH, GOOGLE_DRIVE_FOLDER_ID

router = APIRouter()


# === Pydantic Schemas ===

class DocumentOut(BaseModel):
    id: int
    name: str
    source: str
    gdrive_url: Optional[str] = None
    local_path: Optional[str] = None
    folder_path: Optional[str] = None
    file_extension: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TreeNode(BaseModel):
    name: str
    type: str  # "folder" or "file"
    source: Optional[str] = None  # "local" or "gdrive"
    path: Optional[str] = None
    url: Optional[str] = None
    gdrive_id: Optional[str] = None
    extension: Optional[str] = None
    children: Optional[List['TreeNode']] = None

TreeNode.model_rebuild()


class SyncResult(BaseModel):
    source: str
    documents_found: int
    documents_added: int
    documents_updated: int


# === Document Routes ===

@router.get("/documents", response_model=List[DocumentOut])
def list_documents(
    search: Optional[str] = Query(None, description="Search in document name"),
    source: Optional[str] = Query(None, description="Filter by source: gdrive or local"),
    folder: Optional[str] = Query(None, description="Filter by folder path"),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: Session = Depends(get_db)
):
    """List documents with optional search and filters"""
    query = db.query(Document)

    if search:
        query = query.filter(Document.name.ilike(f"%{search}%"))

    if source:
        query = query.filter(Document.source == source)

    if folder:
        query = query.filter(Document.folder_path.ilike(f"%{folder}%"))

    query = query.order_by(Document.folder_path, Document.name)
    return query.offset(offset).limit(limit).all()


@router.get("/documents/search")
def search_documents(
    q: str = Query(..., min_length=1, description="Search query"),
    db: Session = Depends(get_db)
):
    """Full-text search across documents"""
    search_term = f"%{q}%"
    results = db.query(Document).filter(
        or_(
            Document.name.ilike(search_term),
            Document.folder_path.ilike(search_term),
        )
    ).order_by(Document.name).limit(50).all()

    return [
        {
            "id": doc.id,
            "name": doc.name,
            "source": doc.source.value if hasattr(doc.source, 'value') else doc.source,
            "folder_path": doc.folder_path,
            "url": doc.gdrive_url if doc.source == SourceType.GDRIVE else f"file://{doc.local_path}",
            "extension": doc.file_extension,
        }
        for doc in results
    ]


# === Tree Routes ===

def merge_trees(local_tree, gdrive_tree):
    """Merge local and gdrive trees into one unified tree with both sources"""

    def build_merged(local_node=None, gdrive_node=None):
        name = (local_node or gdrive_node)["name"]

        # Collect files from both sources
        local_files = []
        gdrive_files = []
        local_folders = {}
        gdrive_folders = {}

        if local_node and local_node.get("children"):
            for child in local_node["children"]:
                if child["type"] == "folder":
                    local_folders[child["name"]] = child
                else:
                    child["source"] = "local"
                    local_files.append(child)

        if gdrive_node and gdrive_node.get("children"):
            for child in gdrive_node["children"]:
                if child["type"] == "folder":
                    gdrive_folders[child["name"]] = child
                else:
                    child["source"] = "gdrive"
                    gdrive_files.append(child)

        # Merge subfolders by name
        all_folder_names = sorted(set(list(local_folders.keys()) + list(gdrive_folders.keys())))
        merged_children = []

        for fname in all_folder_names:
            merged_children.append(
                build_merged(local_folders.get(fname), gdrive_folders.get(fname))
            )

        return {
            "name": name,
            "type": "folder",
            "local_files": local_files,
            "gdrive_files": gdrive_files,
            "children": merged_children,
            "has_local": local_node is not None,
            "has_gdrive": gdrive_node is not None,
        }

    return build_merged(local_tree, gdrive_tree)


@router.get("/tree")
def get_combined_tree():
    """Get combined tree of local and Google Drive folders, merged by folder name"""
    local_tree = get_folder_tree(LOCAL_DOCS_PATH)

    gdrive_tree = None
    if GOOGLE_DRIVE_FOLDER_ID:
        try:
            gdrive_tree = get_gdrive_folder_tree(GOOGLE_DRIVE_FOLDER_ID, local_tree.get("name", "GRC"))
        except Exception as e:
            print(f"GDrive error: {e}")

    if gdrive_tree:
        return merge_trees(local_tree, gdrive_tree)
    else:
        # Only local — still return merged format for consistent frontend
        return merge_trees(local_tree, None)


@router.get("/tree/local")
def get_local_tree():
    """Get local folder tree"""
    return get_folder_tree(LOCAL_DOCS_PATH)


@router.get("/tree/gdrive")
def get_gdrive_tree():
    """Get Google Drive folder tree"""
    if not GOOGLE_DRIVE_FOLDER_ID:
        raise HTTPException(status_code=400, detail="Google Drive folder ID not configured")
    return get_gdrive_folder_tree(GOOGLE_DRIVE_FOLDER_ID)


# === Sync Routes ===

@router.post("/sync/local", response_model=SyncResult)
def sync_local_documents(db: Session = Depends(get_db)):
    """Scan local folder and sync documents to database"""
    documents = scan_local_folder(LOCAL_DOCS_PATH)

    added = 0
    updated = 0

    for doc_data in documents:
        existing = db.query(Document).filter(
            Document.local_path == doc_data['local_path']
        ).first()

        if existing:
            # Update existing
            for key, value in doc_data.items():
                if key != 'source':
                    setattr(existing, key, value)
            existing.last_synced = datetime.utcnow()
            updated += 1
        else:
            # Create new
            doc = Document(
                name=doc_data['name'],
                source=SourceType.LOCAL,
                local_path=doc_data['local_path'],
                folder_path=doc_data.get('folder_path'),
                file_extension=doc_data.get('file_extension'),
                mime_type=doc_data.get('mime_type'),
                file_size=doc_data.get('file_size'),
                source_modified_at=doc_data.get('source_modified_at'),
            )
            db.add(doc)
            added += 1

    db.commit()

    return SyncResult(
        source="local",
        documents_found=len(documents),
        documents_added=added,
        documents_updated=updated
    )


@router.post("/sync/gdrive", response_model=SyncResult)
def sync_gdrive_documents(db: Session = Depends(get_db)):
    """Scan Google Drive folder and sync documents to database"""
    if not GOOGLE_DRIVE_FOLDER_ID:
        raise HTTPException(status_code=400, detail="Google Drive folder ID not configured")

    documents = scan_gdrive_folder(GOOGLE_DRIVE_FOLDER_ID)

    added = 0
    updated = 0

    for doc_data in documents:
        existing = db.query(Document).filter(
            Document.gdrive_id == doc_data['gdrive_id']
        ).first()

        if existing:
            for key, value in doc_data.items():
                if key != 'source':
                    setattr(existing, key, value)
            existing.last_synced = datetime.utcnow()
            updated += 1
        else:
            doc = Document(
                name=doc_data['name'],
                source=SourceType.GDRIVE,
                gdrive_id=doc_data['gdrive_id'],
                gdrive_url=doc_data['gdrive_url'],
                folder_path=doc_data.get('folder_path'),
                file_extension=doc_data.get('file_extension'),
                mime_type=doc_data.get('mime_type'),
                file_size=doc_data.get('file_size'),
                source_modified_at=doc_data.get('source_modified_at'),
            )
            db.add(doc)
            added += 1

    db.commit()

    return SyncResult(
        source="gdrive",
        documents_found=len(documents),
        documents_added=added,
        documents_updated=updated
    )


# === Framework Routes (for future control mapping) ===

@router.get("/frameworks")
def list_frameworks(db: Session = Depends(get_db)):
    """List all GRC frameworks"""
    return db.query(Framework).all()


@router.get("/frameworks/{framework_id}/tree")
def get_framework_tree(framework_id: int, db: Session = Depends(get_db)):
    """Get framework as tree structure with domains and controls"""
    framework = db.query(Framework).filter(Framework.id == framework_id).first()
    if not framework:
        raise HTTPException(status_code=404, detail="Framework not found")

    return {
        "id": framework.id,
        "name": framework.name,
        "code": framework.code,
        "type": "framework",
        "children": [
            {
                "id": domain.id,
                "name": f"{domain.code} - {domain.name}",
                "code": domain.code,
                "type": "domain",
                "children": [
                    {
                        "id": control.id,
                        "name": f"{control.code} - {control.name}",
                        "code": control.code,
                        "type": "control",
                        "documents": [
                            {
                                "id": dc.document.id,
                                "name": dc.document.name,
                                "source": dc.document.source.value,
                            }
                            for dc in control.documents
                        ]
                    }
                    for control in sorted(domain.controls, key=lambda c: c.order)
                ]
            }
            for domain in sorted(framework.domains, key=lambda d: d.order)
        ]
    }
