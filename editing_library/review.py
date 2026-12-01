"""Export an offline catalog with native clip and sound players."""

import json
import os
import re
import tempfile
from html import escape
from pathlib import Path, PurePosixPath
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


def local_edit_link(directory, value, extensions):
    if not isinstance(value, str) or not value:
        raise ValueError('Use a file path relative to the library directory.')
    path = PurePosixPath(value)
    file = (directory / path).resolve()
    if (path.is_absolute() or '..' in path.parts or not file.is_relative_to(directory)
            or path.suffix.lower() not in extensions or not file.is_file()):
        raise ValueError(f'Choose an existing {" or ".join(extensions)} file inside the library: {value!r}')
    return '../' + quote(path.as_posix())


def edit_text(edit, key):
    value = edit.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Enter text for {key}.')
    value.encode('utf-8')
    return escape(value.strip())


def edit_decision(decision, draft, titles):
    if not isinstance(decision, dict):
        raise ValueError('Enter each decision as an object.')
    at = decision.get('at')
    references = decision.get('references', [])
    if type(at) is not int or at < 0:
        raise ValueError('Enter the time of each decision as a nonnegative number of whole seconds.')
    if not isinstance(references, list) or any(type(ref) is not int or ref < 1 for ref in references):
        raise ValueError('Use catalog IDs in each decision’s references list.')
    minutes, seconds = divmod(at, 60)
    time = f'{minutes:02}:{seconds:02}'
    links = []
    for ref in references:
        if ref in titles:
            links.append(f'<a data-catalog-link href="#item-{ref}">{escape(titles[ref])}</a>')
        else:
            links.append(f'Catalog entry #{ref} is unavailable')
    evidence = f'<p class="meta">{" · ".join(links)}</p>' if links else ''
    return (f'<li><p><a class="edit-time" href="{draft}#t={at}" data-time="{at}"'
            f' aria-label="Go to {time} in the draft">{time}</a> '
            f'{edit_text(decision, "question")}</p>{evidence}</li>')


def current_edit(directory, entries):
    manifest = directory / 'current-edit.json'
    if not manifest.exists():
        return ''
    try:
        edit = json.loads(manifest.read_text(encoding='utf-8'))
        if not isinstance(edit, dict):
            raise ValueError('Use a JSON object for the edit.')
        title, promise, version = (edit_text(edit, key) for key in ('title', 'promise', 'version'))
        draft = local_edit_link(directory, edit.get('draft'), ('.mp4', '.webm'))
        notes = local_edit_link(directory, edit['notes'], ('.md',)) if 'notes' in edit else ''
        decisions = edit.get('decisions', [])
        if not isinstance(decisions, list):
            raise ValueError('Use a list of decisions.')
        titles = {entry['id']: entry['title'] for entry in entries}
        items = ''.join(edit_decision(decision, draft, titles) for decision in decisions)
    except (OSError, ValueError, RuntimeError) as error:
        return ('<section aria-labelledby="current-edit-title"><h2 id="current-edit-title">'
                'Current edit unavailable</h2>'
                f'<p class="evidence">Check current-edit.json. {escape(str(error))}</p></section>')

    note_link = f'<a href="{notes}">Working notes</a>' if notes else ''
    decision_list = f'<ul class="edit-decisions">{items}</ul>' if items else '<p class="empty">No open decisions.</p>'
    return (f'<section id="current-edit" aria-labelledby="current-edit-title">'
            f'<h2 id="current-edit-title">{title}</h2><p class="subhead">{promise}</p>'
            '<div class="edit-layout"><div>'
            f'<video id="current-draft" controls playsinline preload="metadata" width="640" height="360"'
            f' aria-label="Draft {version}" src="{draft}"></video>'
            f'<p class="edit-links"><a href="{draft}">Open draft {version}</a>{note_link}</p>'
            f'</div><div><h3>Review decisions</h3>{decision_list}</div></div></section>')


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
            'CURRENT_EDIT': current_edit(library.directory, entries), 'ENTRIES': content, 'RUNS': history,
            'RULE_LINK': '<a href="../style-rules.md">Local style rules</a>' if rules.is_file() else '',
        }
        page = re.sub(r'<!-- (CURRENT_EDIT|ENTRIES|RUNS|RULE_LINK) -->', lambda match: substitutions[match[1]],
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
