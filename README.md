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

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `MONGODB_DB` | `s2bvault` | Database name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `llama3.2` | Model name for AI chat |
# S2BVAULT
