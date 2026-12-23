import argparse

from app.rag.resync import sync

parser = argparse.ArgumentParser()
parser.add_argument("--dry-run", action="store_true", help="show what would change, change nothing")
args = parser.parse_args()

report = sync(dry_run=args.dry_run)
print(("DRY RUN: " if args.dry_run else "") + f"unchanged={report.unchanged} added={report.added} deleted={report.deleted}")
