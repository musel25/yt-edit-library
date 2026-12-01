"""Export an offline catalog with native clip and sound players."""

import json
import os
import re
import tempfile
from html import escape
from pathlib import Path
from urllib.parse import quote

TEMPLATE = Path(__file__).with_name('review.html')


def atomic_write(file, content):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=file.parent, delete=False) as stream:
        staging = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            os.replace(staging, file)
        finally:
            staging.unlink(missing_ok=True)


def player(entry):
    if not entry['media']:
        return ''
    media = '../media/' + quote(entry['media'], safe='')
    attributes = f'controls preload="none" loading="lazy" src="{media}" aria-labelledby="item-{entry["id"]}"'
    if entry['kind'] == 'clip':
        preview = f'<video {attributes} width="640" height="360" playsinline></video>'
    else:
        preview = f'<audio {attributes}></audio>'
    return f'<div>{preview}<a href="{media}">Open local file</a></div>'


def card(entry):
    kind, status = escape(entry['kind']), escape(entry['status'])
    facts = [kind.capitalize(), status.capitalize(), f"Added {entry['recorded'][:10]}"]
    if entry['published']:
        facts.append(f"Source date {entry['published']}")
    if entry['duration'] is not None:
        facts.append(f"{entry['duration']:g} s")
    links = []
    if entry['url']:
        links.append(f'<a href="{escape(entry["url"])}">Original source</a>')
    if entry['license_url']:
        links.append(f'<a href="{escape(entry["license_url"])}">{escape(entry["license"])}</a>')
    elif entry['license']:
        links.append(escape(entry['license']))
    if entry['credit']:
        links.append(escape(entry['credit']))
    detail = f'<p class="evidence">{escape(entry["notes"])}</p>' if entry['notes'] else ''
    tags = f'<p class="tag">{escape(entry["tags"])}</p>' if entry['tags'] else ''
    return (f'<article class="entry" data-kind="{kind}" data-status="{status}"><div>'
            f'<h3 id="item-{entry["id"]}">{escape(entry["title"])}</h3>'
            f'<p class="meta">#{entry["id"]} · {" · ".join(facts)}</p>'
            f'<p>{" · ".join(links)}</p>{tags}{detail}</div>{player(entry)}</article>')


def run_note(run):
    return (f'<details class="run"><summary>{escape(run["title"])} · {run["recorded"][:10]}</summary>'
            f'<p class="evidence">{escape(run["notes"])}</p>'
            f'<p><a href="run-{run["id"]}.md">Open Markdown</a></p></details>')


def write_review(library):
    directory = library.directory / 'review'
    directory.mkdir(exist_ok=True)
    with library.db:
        # Serialize exports with writes so an older snapshot cannot replace a newer one.
        library.db.execute('BEGIN IMMEDIATE')
        entries, runs = library.find(), library.runs()
        content = '\n'.join(map(card, entries)) or '<p class="empty">Run a scan or import a clip to fill the catalog.</p>'
        history = '\n'.join(map(run_note, runs)) or '<p class="empty">Run summaries appear here after you record them.</p>'
        rules = library.directory / 'style-rules.md'
        substitutions = {
            'ENTRIES': content, 'RUNS': history,
            'RULE_LINK': '<a href="../style-rules.md">Local style rules</a>' if rules.is_file() else '',
        }
        page = re.sub(r'<!-- (ENTRIES|RUNS|RULE_LINK) -->', lambda match: substitutions[match[1]],
                      TEMPLATE.read_text(encoding='utf-8'))
        for run in runs:
            report = directory / f'run-{run["id"]}.md'
            if not report.exists():
                atomic_write(report, f'# {run["title"]}\n\n{run["recorded"]}\n\n{run["notes"]}\n')
        data = json.dumps({'entries': entries, 'runs': runs}, ensure_ascii=False, indent=2)
        atomic_write(directory / 'catalog.json', data + '\n')
        index = directory / 'index.html'
        atomic_write(index, page)
        return index
