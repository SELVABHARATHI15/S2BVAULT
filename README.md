# S2B Vault

Python web app built with **Reflex**, **MongoDB**, and a **local AI agent** (Ollama).

## Features

### 1. Command Vault
- Save CMD commands with **type** and **description**
- **Dynamic types**: Command types are extracted from your data, not hardcoded
- Bulk import commands from **CSV or Excel files** with duplicate detection
- Filter and browse saved commands in list view
- Copy commands to clipboard
- Chat with a **local AI agent** that uses your vault as context
- **Dark/Light theme** toggle with localStorage persistence

### 2. PDF Merge
- Import multiple PDF files via the web UI
- Set a custom output filename
- Merge and download the combined PDF

### 3. Aptitude Practice
- Practice one question at a time, filter by topic, shuffle questions, and retry wrong answers
- Save attempts and question-bank data in MongoDB
- Add, edit, search, delete, and bulk-import questions from CSV/XLSX
- Drill arithmetic, percentages, squares, and cubes; review scores, timing, and mistakes
- Sync questions one-way from a read-only Google Drive spreadsheet

## Prerequisites

- Python 3.10+
- [MongoDB](https://www.mongodb.com/try/download/community) running locally (or MongoDB Atlas)
- [Ollama](https://ollama.com/) for the local AI agent (optional but recommended)

## Setup

```bash
cd S2BVAULT

python -m venv .venv
.venv\Scripts\activate        # Windows

pip install -r requirements.txt

copy .env.example .env
# Edit .env with your MongoDB URI and Ollama settings

reflex init
reflex run
```

Open **http://localhost:3000** in your browser.

## Ollama setup

```bash
ollama serve
ollama pull llama3.2
```

Set `OLLAMA_MODEL` in `.env` to match the model you pulled.

## Google Drive aptitude sync

1. In Google Cloud Console, enable the **Google Drive API** and create a service
   account. Create a JSON key and store it securely; do not add it to the
   repository.
2. Share the target spreadsheet with the service account's email address as a
   **Viewer**. The application requests the Drive `drive.readonly` scope only.
3. Set `GOOGLE_SERVICE_ACCOUNT_JSON` to either the service-account JSON content
   or the path to its JSON file. Set `APTITUDE_FILE_ID` to the ID in the
   spreadsheet's Drive URL, and set a strong `ADMIN_PIN`.
4. Restart the app, open **Manage Aptitude**, enter the admin PIN, then select
   **Sync from Drive**. Google Sheets are exported as XLSX; uploaded `.xlsx`
   files are downloaded directly.

The workbook's first sheet must contain these case-insensitive headers:
`topic`, `question`, `option_a`, `option_b`, `option_c`, `option_d`,
`option_e`, `answer`, and `explanation`. Sync updates matching topic/question
records, adds new ones, and never deletes questions. Rows with invalid data,
duplicate rows, or unchanged content are reported as skipped with reasons.
CSV/XLSX imports are limited to 2 MB and 2,000 rows.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `MONGODB_DB` | `s2bvault` | Database name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `llama3.2` | Model name for AI chat |
| `ADMIN_PIN` | — | PIN required for aptitude changes, imports, and Drive sync |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | — | Service account JSON content or path for read-only Drive access |
| `APTITUDE_FILE_ID` | — | Google Drive ID of the source Sheet or `.xlsx` file |
# S2BVAULT
