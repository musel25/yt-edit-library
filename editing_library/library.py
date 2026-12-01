"""Persistent research and asset records for one local library."""

import hashlib
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

KINDS = ('reference', 'update', 'clip', 'sound')
MEDIA_KINDS = ('clip', 'sound')
STATUSES = ('candidate', 'reviewed', 'skipped', 'saved')
TRACKING = {'fbclid', 'gclid', 'mc_cid', 'mc_eid'}
MEDIA_SUFFIXES = {
    'clip': {'.mp4', '.mov', '.mkv', '.webm', '.m4v'},
    'sound': {'.wav', '.mp3', '.m4a', '.ogg', '.opus', '.flac', '.aac'},
}

SCHEMA = '''
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    identity TEXT NOT NULL UNIQUE,
    url TEXT,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    published TEXT,
    status TEXT NOT NULL DEFAULT 'candidate',
    recorded TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '',
    media TEXT,
    digest TEXT UNIQUE,
    license TEXT,
    license_url TEXT,
    credit TEXT,
    duration REAL
);
CREATE TABLE IF NOT EXISTS aliases (
    url TEXT PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES entries(id)
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    recorded TEXT NOT NULL,
    notes TEXT NOT NULL
);
'''


def canonical_url(value):
    value = value.strip()
    parts = urlsplit(value)
    if (parts.scheme not in ('http', 'https') or not parts.hostname or parts.username
            or parts.password or re.search(r'\s', value)):
        raise ValueError('Use a public http or https URL without credentials.')
    host = parts.hostname.lower()
    query = parse_qsl(parts.query, keep_blank_values=True)
    pieces = parts.path.strip('/').split('/')
    video = None
    if host == 'youtu.be':
        video = pieces[0]
    elif host in {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'}:
        if pieces == ['watch']:
            video = dict(query).get('v')
        elif len(pieces) == 2 and pieces[0] in {'shorts', 'embed', 'live'}:
            video = pieces[1]
    if video and re.fullmatch(r'[\w-]{11}', video, flags=re.ASCII):
        return f'https://www.youtube.com/watch?v={video}'
    query = sorted((key, item) for key, item in query
                   if not key.lower().startswith('utm_') and key.lower() not in TRACKING)
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip('/') or '/',
                       urlencode(query), ''))


def required(value, name):
    value = value.strip()
    if not value:
        raise ValueError(f'{name} is required.')
    return value


def now():
    return datetime.now(UTC).isoformat(timespec='seconds')


def media_duration(file, kind):
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-show_entries',
             'format=duration:stream=codec_type:stream_disposition=attached_pic',
             '-of', 'json', str(file)],
            capture_output=True, text=True, timeout=30, check=True,
        )
        details = json.loads(result.stdout)
        duration = float(details['format']['duration'])
    except FileNotFoundError as error:
        raise ValueError('Install FFmpeg to import clips and sounds.') from error
    except (subprocess.SubprocessError, KeyError, ValueError) as error:
        raise ValueError('FFprobe could not read a media file with a duration.') from error
    wanted = 'video' if kind == 'clip' else 'audio'
    if not math.isfinite(duration) or duration <= 0 or not any(
        stream['codec_type'] == wanted and not stream.get('disposition', {}).get('attached_pic')
        for stream in details.get('streams', [])
    ):
        raise ValueError(f'The file needs a playable {wanted} stream.')
    return round(duration, 3)


class Library:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.directory / 'library.sqlite3', timeout=15)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def entry(self, entry_id):
        row = self.db.execute('SELECT * FROM entries WHERE id = ?', (entry_id,)).fetchone()
        if row is None:
            raise ValueError(f'Entry {entry_id} does not exist.')
        return dict(row)

    def seen(self, url):
        key = canonical_url(url)
        alias = self.db.execute('SELECT entry_id FROM aliases WHERE url = ?', (key,)).fetchone()
        if alias:
            return self.entry(alias['entry_id'])
        row = self.db.execute('SELECT * FROM entries WHERE identity = ?', (key,)).fetchone()
        return dict(row) if row else None

    def record(self, kind, url, title, published=None, tags='', notes=''):
        if kind not in KINDS:
            raise ValueError(f'Unknown kind: {kind}')
        title = required(title, 'Title')
        key = canonical_url(url)
        if published:
            published = date.fromisoformat(published).isoformat()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            existing = self.seen(key)
            if existing:
                return existing, False
            cursor = self.db.execute(
                'INSERT INTO entries(identity, url, kind, title, published, recorded, tags, notes) '
                'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (key, key, kind, title, published, now(), tags, notes),
            )
            return self.entry(cursor.lastrowid), True

    def find(self, query='', kind=None, status=None):
        clauses, values = [], []
        if kind:
            clauses.append('kind = ?')
            values.append(kind)
        if status:
            clauses.append('status = ?')
            values.append(status)
        for term in query.split():
            clauses.append("instr(lower(title || ' ' || tags || ' ' || notes || ' ' || coalesce(url, '')), ?) > 0")
            values.append(term.lower())
        sql = 'SELECT * FROM entries'
        if clauses:
            sql += ' WHERE ' + ' AND '.join(clauses)
        return [dict(row) for row in self.db.execute(sql + ' ORDER BY id DESC', values)]

    def review_entry(self, entry_id, status, notes):
        if status not in ('reviewed', 'skipped'):
            raise ValueError('Use reviewed or skipped.')
        notes = required(notes, 'Review notes')
        with self.db:
            cursor = self.db.execute(
                "UPDATE entries SET status = ?, notes = ? WHERE id = ? AND status != 'saved'",
                (status, notes, entry_id),
            )
            if not cursor.rowcount:
                raise ValueError('Review requires an existing reference or candidate entry.')
        return self.entry(entry_id)

    def save_asset(self, kind, file, *, title, url=None, owned=False, license=None,
                   license_url=None, credit='', tags='', notes=''):
        if kind not in MEDIA_KINDS:
            raise ValueError('Use clip or sound for an asset.')
        title = required(title, 'Title')
        file = Path(file).expanduser().resolve()
        suffix = file.suffix.lower()
        if not file.is_file() or suffix not in MEDIA_SUFFIXES[kind]:
            raise ValueError(f'Choose an existing {kind} file with a supported extension.')
        if not owned:
            if not url or not license or not license_url:
                raise ValueError('An external asset needs a source URL, license, and license URL.')
            license = required(license, 'License')
            license_url = canonical_url(license_url)
            if license.casefold() not in {'cc0', 'public domain'} and not credit.strip():
                raise ValueError('Record who to credit for this license.')
        else:
            license, license_url = 'Owned / original', None
            if not notes.strip():
                notes = f'Local source file: {file.name}'
        key = canonical_url(url) if url else None
        existing = self.seen(key) if key else None
        if existing and existing['status'] == 'saved':
            return existing, False

        media = self.directory / 'media'
        media.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=media, suffix=suffix, delete=False) as temp:
            staged = Path(temp.name)
        try:
            shutil.copyfile(file, staged)
            with staged.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            duration = media_duration(staged, kind)
            return self._save_staged(kind, key, title, license, license_url, credit, tags,
                                     notes, media, staged, digest, duration)
        finally:
            staged.unlink(missing_ok=True)

    def _save_staged(self, kind, key, title, license, license_url, credit, tags, notes,
                     media, staged, digest, duration):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            existing = self.seen(key) if key else None
            if existing and existing['status'] == 'saved':
                return existing, False
            if existing and existing['kind'] != kind:
                raise ValueError('The source URL belongs to a different kind of entry.')
            duplicate = self.db.execute('SELECT * FROM entries WHERE digest = ?', (digest,)).fetchone()
            if duplicate:
                if key:
                    self.db.execute('INSERT INTO aliases VALUES (?, ?)', (key, duplicate['id']))
                if existing:
                    self.db.execute("UPDATE entries SET status = 'skipped', notes = ? WHERE id = ?",
                                    (f"Duplicate of saved asset #{duplicate['id']}.", existing['id']))
                return dict(duplicate), False
            name = digest + staged.suffix
            identity = key or f'file:sha256:{digest}'
            if existing and not tags.strip():
                tags = existing['tags']
            bind = (title, notes or (existing['notes'] if existing else ''), tags, name, digest,
                    license, license_url, credit, duration)
            if existing:
                entry_id = existing['id']
                self.db.execute(
                    "UPDATE entries SET status = 'saved', title = ?, notes = ?, tags = ?, media = ?, "
                    'digest = ?, license = ?, license_url = ?, credit = ?, duration = ? WHERE id = ?',
                    (*bind, entry_id),
                )
            else:
                cursor = self.db.execute(
                    'INSERT INTO entries(identity, url, kind, recorded, status, title, notes, tags, '
                    "media, digest, license, license_url, credit, duration) VALUES (?, ?, ?, ?, 'saved', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (identity, key, kind, now(), *bind),
                )
                entry_id = cursor.lastrowid
            os.replace(staged, media / name)
            return self.entry(entry_id), True

    def finish(self, title, notes):
        with self.db:
            cursor = self.db.execute('INSERT INTO runs(title, recorded, notes) VALUES (?, ?, ?)',
                                     (required(title, 'Run title'), now(), required(notes, 'Run notes')))
        return cursor.lastrowid

    def runs(self):
        return [dict(row) for row in self.db.execute('SELECT * FROM runs ORDER BY id DESC')]
