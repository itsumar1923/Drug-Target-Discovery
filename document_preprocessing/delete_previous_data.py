import os
import re
import uuid
from pathlib import Path

DATA_DIR = Path("data")

def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def clear_existing_pdfs():
    """Delete only PDF files in the data dir (keep other assets safe)."""
    ensure_data_dir()
    for p in DATA_DIR.glob("*.pdf"):
        try:
            p.unlink()
        except Exception as e:
            # If a file is locked, surface but continue
            print(f"Warning: couldn't delete {p}: {e}")

def sanitize_filename(name: str) -> str:
    # Keep alphanum, dot, dash, underscore; replace everything else with underscore
    name = name.strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return name or f"file_{uuid.uuid4().hex[:8]}.pdf"

def save_uploaded_pdfs(uploaded_files):
    """
    Save multiple uploaded PDFs into data/ and return list of absolute paths.
    Adds a short unique suffix if a filename collision occurs.
    """
    ensure_data_dir()
    saved_paths = []
    for uf in uploaded_files:
        base = sanitize_filename(uf.name)
        dest = DATA_DIR / base

        if dest.exists():
            stem, suffix = dest.stem, dest.suffix
            dest = DATA_DIR / f"{stem}_{uuid.uuid4().hex[:8]}{suffix}"

        with open(dest, "wb") as f:
            f.write(uf.getbuffer())

        saved_paths.append(str(dest.resolve()))

    return saved_paths