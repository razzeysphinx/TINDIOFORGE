"""Local consistent SQLite backup and verification; never overwrite a destination."""
import argparse
import os
import sqlite3
from pathlib import Path

def backup(source,destination):
    source=Path(source).resolve(strict=True)
    destination=Path(destination)
    if not source.is_file():
        raise ValueError("Source must be a database file")
    # Reserve exclusively with restrictive permissions; no existing file overwritten.
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.close(fd)
    try:
        src=sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)
        try:
            dst=sqlite3.connect(destination)
            try:
                src.backup(dst)
                if dst.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                    raise ValueError("Backup integrity check failed")
                if dst.execute("PRAGMA foreign_key_check").fetchall():
                    raise ValueError("Backup foreign key check failed")
                # Do not copy active bearer sessions into a restorable snapshot.
                if dst.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='session'").fetchone():
                    with dst:
                        dst.execute("DELETE FROM session")
            finally:
                dst.close()
        finally:
            src.close()
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    args=parser.parse_args()
    print(backup(args.source,args.destination))
