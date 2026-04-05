# GRC DocNav

Document Navigator for GRC Compliance - Find compliance documents fast!

## Features

- Tree view of documents from Google Drive and Local folders
- Fast search across all documents
- Click to open documents directly
- Sync documents from multiple sources

## Prerequisites

- Python 3.9+
- Node.js 18+
- (Optional) Google Cloud account for Google Drive integration

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env and set your LOCAL_DOCS_PATH
```

### 2. Configure Local Documents

Edit `backend/.env`:

```env
# Set path to your GRC documents folder
LOCAL_DOCS_PATH=/Users/yourname/Documents/GRC
```

### 3. Run Backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Backend will run at: http://localhost:8000
API docs at: http://localhost:8000/docs

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend will run at: http://localhost:3000

## Usage

1. Open http://localhost:3000
2. Click "Sync Local" to scan your local documents folder
3. Use the search bar to find documents
4. Click on any file in the tree to open it

## Google Drive Integration (Optional)

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable "Google Drive API"
4. Create OAuth 2.0 credentials (Desktop App)
5. Download `credentials.json`

### 2. Configure

1. Place `credentials.json` in `backend/` folder
2. Edit `backend/.env`:

```env
GOOGLE_DRIVE_FOLDER_ID=your_folder_id_here
GOOGLE_CREDENTIALS_PATH=./credentials.json
```

To get folder ID, open Google Drive folder and copy ID from URL:
`https://drive.google.com/drive/folders/FOLDER_ID_HERE`

### 3. First Run

1. Run backend
2. Click "Sync GDrive" button
3. Browser will open for Google OAuth consent
4. Authorize the app
5. Documents will sync

## Project Structure

```
grc-docnav/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── connectors/    # Google Drive & Local scanners
│   │   ├── models/        # Database models
│   │   ├── config.py      # Configuration
│   │   ├── database.py    # Database setup
│   │   └── main.py        # FastAPI app
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── components/    # React components
    │   ├── App.jsx        # Main app
    │   └── App.css        # Styles
    └── package.json
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/tree` | GET | Get combined folder tree |
| `/api/tree/local` | GET | Get local folder tree |
| `/api/tree/gdrive` | GET | Get Google Drive tree |
| `/api/documents/search?q=` | GET | Search documents |
| `/api/sync/local` | POST | Sync local documents |
| `/api/sync/gdrive` | POST | Sync Google Drive documents |

## Future Enhancements

- [ ] Control mapping (assign documents to ISO 27001, SOC2 controls)
- [ ] Tags and categories
- [ ] Document expiry reminders
- [ ] Full-text search with Meilisearch
- [ ] Audit trail logging
