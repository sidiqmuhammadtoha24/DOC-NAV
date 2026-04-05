from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


class SourceType(str, enum.Enum):
    GDRIVE = "gdrive"
    LOCAL = "local"


class Document(Base):
    """Document metadata"""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(500), nullable=False)
    source = Column(Enum(SourceType), nullable=False)

    # For Google Drive
    gdrive_id = Column(String(100), nullable=True)
    gdrive_url = Column(String(500), nullable=True)

    # For Local files
    local_path = Column(String(1000), nullable=True)

    # Common metadata
    mime_type = Column(String(100))
    file_extension = Column(String(20))
    folder_path = Column(String(1000))  # Virtual folder path for organization
    file_size = Column(Integer)  # in bytes

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)
    source_modified_at = Column(DateTime)  # When file was modified in source

    # Relations
    controls = relationship("DocumentControl", back_populates="document", cascade="all, delete-orphan")
    tags = relationship("DocumentTag", back_populates="document", cascade="all, delete-orphan")


class DocumentControl(Base):
    """Many-to-many relation between documents and controls"""
    __tablename__ = "document_controls"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    control_id = Column(Integer, ForeignKey("controls.id"), nullable=False)
    notes = Column(Text)  # Optional notes about why this doc is evidence for this control

    document = relationship("Document", back_populates="controls")
    control = relationship("Control", back_populates="documents")


class Tag(Base):
    """Tags for additional categorization"""
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    color = Column(String(7), default="#6366f1")  # Hex color

    documents = relationship("DocumentTag", back_populates="tag")


class DocumentTag(Base):
    """Many-to-many relation between documents and tags"""
    __tablename__ = "document_tags"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=False)

    document = relationship("Document", back_populates="tags")
    tag = relationship("Tag", back_populates="documents")
