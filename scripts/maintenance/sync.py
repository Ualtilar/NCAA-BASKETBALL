import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

OLD_DB = BASE_DIR / "database" / "data" / "scouting.db"
NEW_DB = BASE_DIR / "data" / "scouting.db"

source = sqlite3.connect(OLD_DB)
destination = sqlite3.connect(NEW_DB)

source.backup(destination)

source.close()
destination.close()

print("Database synchronization complete.")
