"""Back-up van de MyIQ-database (veilig tijdens gebruik via de SQLite-backup-API).

Gebruik (in de container, dagelijks via systemd-timer op de host):
  python3 -m iqmeter.backup            -> /data/backups/myiq-JJJJMMDD-UUMM.db, bewaart de laatste 14
"""
from __future__ import annotations

import datetime as dt
import glob
import os
import sqlite3
import sys

BEWAAR = 14


def backup(db_path: str, out_dir: str, keep: int = BEWAAR) -> str:
    os.makedirs(out_dir, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    target = os.path.join(out_dir, f"myiq-{stamp}.db")
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(target)
    with dst:
        src.backup(dst)
    dst.close()
    src.close()
    os.chmod(target, 0o600)
    files = sorted(glob.glob(os.path.join(out_dir, "myiq-*.db")))
    for old in files[:-keep]:
        os.remove(old)
    return target


if __name__ == "__main__":
    db = os.environ.get("MYIQ_DB", "/data/myiq.db")
    out = os.path.join(os.path.dirname(db), "backups")
    print(backup(db, out), file=sys.stderr)
