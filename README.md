# YouTube Editing Library

A local research and media library for AI-assisted YouTube editing. The agent researches recent references and tool updates, finds reusable clips and sounds, and keeps a record you can inspect.

## Start here

Open this repository as a project in Codex or Claude Code. Tell the agent:

> Run the editing library workflow. Look for new references, tool updates, clips, and sounds. Show me what you found in the local review page.

The repository has instructions for both agents. On a new checkout, use `uv sync --locked` to prepare Python. The tools need Python 3.11 or later and `uv`. Install FFmpeg to import and validate media.

## Inspect your library

Open **`.library/review/index.html`** after a run. It works from disk. Search or filter the catalog, play clips and sounds, and open the original sources and licenses. The page also links to the run notes and a JSON export. To update it by hand:

```sh
uv run --locked python -m editing_library review
xdg-open .library/review/index.html
```

The first feed scan queues two Nick Saraev references and one Michael Reeves reference. Later scans return only newly added entries inside the selected date window. Edit [the feed configuration](config/sources.toml) to follow another creator or release feed. The agent also uses targeted search for fresh techniques and relevant assets.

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
