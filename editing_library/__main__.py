"""Command-line entry point. Run from the repository with uv."""

import argparse
import json
import sqlite3
from pathlib import Path

from .discovery import load_sources, scan
from .library import KINDS, MEDIA_KINDS, STATUSES, Library
from .review import write_review

ROOT = Path(__file__).resolve().parents[1]


def parser():
    cli = argparse.ArgumentParser(description='Discover and review material for YouTube edits.')
    cli.add_argument('--data-dir', type=Path, default=ROOT / '.library', help='Local library directory')
    cli.add_argument('--sources', type=Path, default=ROOT / 'config/sources.toml', help='Atom feed configuration')
    commands = cli.add_subparsers(dest='action', required=True)

    discover = commands.add_parser('scan', help='Add fresh items from configured feeds')
    discover.add_argument('--days', type=int, default=30, help='Publication window, in days')

    seen = commands.add_parser('seen', help='Look up a URL before reviewing or downloading')
    seen.add_argument('url')

    record = commands.add_parser('record', help='Record a candidate from a targeted search')
    record.add_argument('kind', choices=KINDS)
    record.add_argument('url')
    record.add_argument('--title', required=True)
    record.add_argument('--published', help='Source date in YYYY-MM-DD format')
    record.add_argument('--tags', default='')
    record.add_argument('--notes', type=Path)

    find = commands.add_parser('find', help='Search the local catalog')
    find.add_argument('query', nargs='?', default='')
    find.add_argument('--kind', choices=KINDS)
    find.add_argument('--status', choices=STATUSES)

    for name, help_text in [('study', 'Save evidence and editorial notes'), ('skip', 'Record why a candidate was skipped')]:
        edit = commands.add_parser(name, help=help_text)
        edit.add_argument('id', type=int)
        edit.add_argument('--notes', type=Path, required=True)

    save = commands.add_parser('import-asset', help='Copy a reusable clip or sound into the local library')
    save.add_argument('kind', choices=MEDIA_KINDS)
    save.add_argument('file', type=Path)
    save.add_argument('--title', required=True)
    save.add_argument('--owned', action='store_true', help='The footage or sound is yours to reuse')
    save.add_argument('--url', help='The asset page, including its source and provenance')
    save.add_argument('--license')
    save.add_argument('--license-url')
    save.add_argument('--credit', default='')
    save.add_argument('--tags', default='')
    save.add_argument('--notes', type=Path)

    finish = commands.add_parser('finish', help='Archive a run summary and refresh the review page')
    finish.add_argument('--title', required=True)
    finish.add_argument('--notes', type=Path, required=True)
    commands.add_parser('review', help='Refresh the local review page and JSON export')
    return cli


def read_notes(file):
    return file.read_text(encoding='utf-8') if file else ''


def run(args, library):
    if args.action == 'scan':
        result = scan(library, load_sources(args.sources), days=args.days)
        return {**result, 'review': str(write_review(library))}
    if args.action == 'seen':
        return library.seen(args.url)
    if args.action == 'find':
        return library.find(args.query, args.kind, args.status)
    if args.action == 'record':
        if args.kind == 'update' and not args.published:
            raise ValueError('An update needs a source date in --published.')
        entry, created = library.record(args.kind, args.url, args.title, args.published, args.tags,
                                        read_notes(args.notes))
        return {'new': created, 'entry': entry}
    if args.action in ('study', 'skip'):
        status = 'reviewed' if args.action == 'study' else 'skipped'
        return library.review_entry(args.id, status, read_notes(args.notes))
    if args.action == 'import-asset':
        entry, created = library.save_asset(
            args.kind, args.file, title=args.title, url=args.url, owned=args.owned,
            license=args.license, license_url=args.license_url, credit=args.credit,
            tags=args.tags, notes=read_notes(args.notes),
        )
        return {'new': created, 'entry': entry}
    if args.action == 'finish':
        run_id = library.finish(args.title, read_notes(args.notes))
        return {'run_id': run_id, 'review': str(write_review(library))}
    return {'review': str(write_review(library))}


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        with Library(args.data_dir) as library:
            result = run(args, library)
    except (OSError, KeyError, TypeError, ValueError, sqlite3.Error) as error:
        cli.exit(1, f'Error: {error}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
