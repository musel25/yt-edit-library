"""Read public Atom feeds and add fresh items to the local history."""

import tomllib
from datetime import UTC, date, datetime, timedelta
from http.client import HTTPException
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from .library import KINDS, canonical_url, required

ATOM = '{http://www.w3.org/2005/Atom}'
MAX_FEED_BYTES = 2_000_000


def load_sources(path):
    with path.open('rb') as stream:
        sources = tomllib.load(stream)
    for feed in sources.get('feeds', []):
        required(feed['name'], 'Feed name')
        canonical_url(feed['url'])
        if feed['kind'] not in KINDS:
            raise ValueError(f"Unknown kind for {feed['name']}.")
    for starter in sources.get('baselines', []):
        canonical_url(starter['url'])
        required(starter['title'], 'Reference title')
    return sources


def fetch_feed(url):
    request = Request(url, headers={'User-Agent': 'yt-edit-library/1.0 (local Atom reader)'})
    with urlopen(request, timeout=12) as response:
        body = response.read(MAX_FEED_BYTES + 1)
    if len(body) > MAX_FEED_BYTES:
        raise ValueError('Feed exceeds the 2 MB response limit.')
    return body


def parse_feed(body):
    root = ElementTree.fromstring(body)
    if root.tag != ATOM + 'feed':
        raise ValueError('Expected an Atom feed.')
    for entry in root.findall(ATOM + 'entry'):
        title = entry.findtext(ATOM + 'title', '').strip()
        link = next((item.get('href') for item in entry.findall(ATOM + 'link')
                     if item.get('rel', 'alternate') == 'alternate' and item.get('href')), None)
        stamp = entry.findtext(ATOM + 'published') or entry.findtext(ATOM + 'updated')
        if title and link and stamp:
            try:
                yield title, canonical_url(link), date.fromisoformat(stamp[:10])
            except ValueError:
                continue


def scan(library, sources, *, days=30, today=None, fetch=fetch_feed):
    if days < 1:
        raise ValueError('The discovery window must be at least one day.')
    today = today or datetime.now(UTC).date()
    cutoff = today - timedelta(days=days)
    result = {'from': cutoff.isoformat(), 'through': today.isoformat(), 'new': [], 'feeds': []}
    for starter in sources.get('baselines', []):
        entry, created = library.record('reference', starter['url'], starter['title'],
                                        starter.get('published'), 'baseline')
        if created:
            result['new'].append(entry)
    for feed in sources.get('feeds', []):
        stats = {'name': feed['name'], 'new': 0, 'seen': 0, 'old': 0}
        result['feeds'].append(stats)
        try:
            entries = list(parse_feed(fetch(feed['url'])))
        except (OSError, HTTPException, ValueError, ElementTree.ParseError) as error:
            stats['error'] = str(error)
            continue
        for title, url, published in entries:
            if not cutoff <= published <= today:
                stats['old'] += 1
                continue
            entry, created = library.record(feed['kind'], url, title, published.isoformat(), feed['name'])
            stats['new' if created else 'seen'] += 1
            if created:
                result['new'].append(entry)
    return result
