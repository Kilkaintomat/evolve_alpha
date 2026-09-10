"""Read generation counters without opening a writer or printing private prompts."""
import argparse
import json
from pathlib import Path
import sqlite3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('journal', type=Path)
    args = parser.parse_args()
    with sqlite3.connect(args.journal.resolve().as_uri()+'?mode=ro', uri=True) as db:
        print(json.dumps({
            'states': dict(db.execute('SELECT state,COUNT(*) FROM jobs GROUP BY state')),
            'events': dict(db.execute('SELECT kind,COUNT(*) FROM events GROUP BY kind')),
        }, indent=2))


if __name__ == '__main__':
    main()
