from sqlalchemy import Column, Integer, String, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base


class Framework(Base):
    """GRC Framework (e.g., ISO 27001, SOC2, PCI-DSS)"""
    __tablename__ = "frameworks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # e.g., "ISO 27001:2022"
    code = Column(String(50), unique=True, nullable=False)  # e.g., "ISO27001"
    description = Column(Text)

    domains = relationship("Domain", back_populates="framework", cascade="all, delete-orphan")


class Domain(Base):
    """Domain/Clause within a framework (e.g., A.5 Information Security Policies)"""
    __tablename__ = "domains"

    id = Column(Integer, primary_key=True, index=True)
    framework_id = Column(Integer, ForeignKey("frameworks.id"), nullable=False)
    code = Column(String(50), nullable=False)  # e.g., "A.5"
    name = Column(String(200), nullable=False)  # e.g., "Information Security Policies"
    description = Column(Text)
    order = Column(Integer, default=0)

    framework = relationship("Framework", back_populates="domains")
    controls = relationship("Control", back_populates="domain", cascade="all, delete-orphan")


class Control(Base):
    """Specific control within a domain (e.g., A.5.1.1 Policies for information security)"""
    __tablename__ = "controls"

    id = Column(Integer, primary_key=True, index=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    code = Column(String(50), nullable=False)  # e.g., "A.5.1.1"
    name = Column(String(300), nullable=False)
    description = Column(Text)
    order = Column(Integer, default=0)

    domain = relationship("Domain", back_populates="controls")
    documents = relationship("DocumentControl", back_populates="control")
