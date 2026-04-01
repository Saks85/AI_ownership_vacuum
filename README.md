# Multi-Modal IP Provenance & Licensing System

This project implements a Tiered Ownership Framework (TOF) workflow for AI-assisted assets.

## Architecture

- `backend/`: FastAPI fingerprint vault + originality scoring + SQLite ledger
- `frontend/`: React + Tailwind dashboard for ingestion, comparison, gauge meter, and certificate export

## Backend Features

- Text fingerprinting with MinHash and LSH near-duplicate detection (`datasketch`)
- Image fingerprinting with pHash (`imagehash`)
- Code fingerprinting via recursive AST control-flow walker (`ast`) that ignores variable names
- Audio spectral fingerprinting (`librosa`) robust to bitrate/transcoding changes
- HCS and TOF mapping:
  - Tier 1: `< 20%`
  - Tier 2: `20% - 50%`
  - Tier 3: `> 50%`
- JSON Digital Birth Certificate generation
- Mock on-chain ledger simulation with SQLite and SQLAlchemy

## Run Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run Frontend

```bash
cd frontend
npm install
npm run dev
```

## Usage

1. Upload two files of the same modality (`.txt`, `.py`, `.png`, `.mp3`, etc.) in the dashboard.
2. Click **Run Fingerprint & TOF Analysis**.
3. Review side-by-side preview, originality gauge, and TOF tier.
4. Export the JSON certificate with **Download Certificate**.
