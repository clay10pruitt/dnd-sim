"""
Reset the database: drops all tables and recreates them.
WARNING: this permanently deletes all data.

Usage (from backend/ with venv active):
    python reset_db.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import models  # noqa: F401 — registers all ORM classes before drop/create
from database import Base, engine


def reset():
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("Recreating all tables...")
    Base.metadata.create_all(bind=engine)
    print("Done. Database is now empty.")


if __name__ == "__main__":
    confirm = input("This will delete ALL data. Type 'yes' to confirm: ")
    if confirm.strip().lower() == "yes":
        reset()
    else:
        print("Aborted.")
