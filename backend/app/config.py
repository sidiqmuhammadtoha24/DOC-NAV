import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/grc_docs.db")

# Google Drive settings
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
GOOGLE_CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", str(BASE_DIR / "credentials.json"))

# Local folder settings
LOCAL_DOCS_PATH = os.getenv("LOCAL_DOCS_PATH", str(Path.home() / "Documents" / "GRC"))

# Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# App settings
APP_NAME = "GRC DocNav"
DEBUG = os.getenv("DEBUG", "true").lower() == "true"
