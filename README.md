# YouTube Editing Library

A local discovery library for YouTube editing. Use it to study creator references, find reusable clips and sounds, and track editing tool updates. Use the separate `yt_edit` project to turn recordings into edited videos.

## Start here

Open this repository as a project in Codex or Claude Code. Give the agent a topic or an edit question.

> Run a discovery pass for making terminal demos readable on a phone. Check the existing catalog. Save useful references and tell me what to try.

For a question from `yt_edit`, include the draft version and time if available. Run a feed scan when you want to check what creators and tools have released.

The repository has instructions for both agents. On a new checkout, use `uv sync --locked` to prepare Python. The tools need Python 3.11 or later and `uv`. Install FFmpeg to import and validate media.

## Inspect your library

Open **`.library/review/index.html`** after a run. It works from disk. When you set a [current draft](docs/workflow.md#review-the-current-draft), the player and decisions appear above the catalog. You can also search the catalog, play saved media, and open sources, licenses, and run notes. To update the page by hand, run these commands.

```sh
uv run --locked python -m editing_library review
xdg-open .library/review/index.html
```

Edit [the feed configuration](config/sources.toml) to follow more creators or software releases. The first scan queues three starting references. Later scans report new entries within the date window.

- [Runbook and command examples](docs/workflow.md)
- [Baseline editing rules](docs/editing-rules.md)
- [Agent instructions](AGENTS.md)
- [Research skill](.agents/skills/yt-edit-research/SKILL.md)

## How repeat runs work

The local database keeps a record of candidate, reviewed, skipped, and saved items. It recognizes different URLs for the same YouTube video and uses a file hash to detect identical media. The agent also checks for a repeated technique or a different encode before adding it. Use the same checkout and data directory between runs. The original media, database, and reports live inside the Git-ignored `.library/` directory. Back up that directory to preserve the history.

The setup runs on request. To store data somewhere else, put `--data-dir /path/to/library` before the command and choose an absolute path outside this checkout. `--sources /path/to/sources.toml` lets you test a different feed list.

## Verify the setup

```sh
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
```
