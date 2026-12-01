# How to run the library

Open this checkout in Codex or Claude Code. Ask it to **run the editing library workflow**. Use this runbook to inspect or repeat any part by hand.

## Scan and choose what to study

```sh
uv run --locked python -m editing_library scan --days 30
uv run --locked python -m editing_library find --status candidate
uv run --locked python -m editing_library seen 'https://youtu.be/8c6JZ18W0Bo?t=20'
```

`scan` reads the configured Atom feeds. `new` contains entries created in this scan. Each feed reports counts for new, seen, and out-of-window entries. If a feed fails, the result includes its error. The other feeds still run. Retry the failed source in a later scan. A source without a usable date or link stays out of the feed results. The first scan queues the baseline reference videos once, including older ones.

The default window is 30 days. The program uses the publication date if the feed supplies one, and the update date otherwise. Keep the date and link to the primary source when you record a release from search. Search for recent information that can change a cut, an asset choice, or the current tools. Give different versions of a tool their own source links. Use `find` to identify mirrors and repeated advice that has a different URL.

When you find a clip or sound candidate that fills a gap, record the original asset page before doing further work. Add a preview or download only from a source that allows reuse for the project. This creates a candidate in the local catalog:

```sh
uv run --locked python -m editing_library record clip 'https://example.org/clip' \
  --title 'Example clip candidate' --tags 'boot, hardware'
```

The URL above is an example. In a real run use the original source page for the item. A `seen` result of `null` means the URL is new to this library. A record with `candidate` status is still in the queue. `reviewed`, `saved`, and `skipped` records preserve the outcome for future runs.

## Record the evidence

Use the creator's original video for the study. Inspect the picture and sound at the hook, the first demo, and the payoff as relevant. Captions help locate sections. Check footage before making a claim about visual timing. Keep notes short and specific.

A study note should include:

- **Timestamp and source link** for each useful section.
- **Picture and audio.** What is visible, what is audible, and the order in which each changes.
- **Technique and test.** What you would try in this user's edit. Give an observable result, such as making a terminal result readable on a phone.
- **Limits.** State which details come only from a transcript or a chapter title.

Write those notes to a local file and pass it to `study`. You can also record why a candidate is unsuitable with `skip`.

```sh
uv run --locked python -m editing_library study 1 --notes .library/study-notes.md
uv run --locked python -m editing_library skip 2 --notes .library/skip-notes.md
```

## Bring in a clip or sound

Look in the local catalog by role first. Then check [Pexels](https://www.pexels.com/license/), [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia), or [Freesound](https://freesound.org/help/faq/) for a genuine gap. Check the asset's own page and terms. For YouTube music and effects, use the [YouTube Audio Library](https://support.google.com/youtube/answer/3376882?hl=en) and copy any required credit. A creator's video can teach a technique. Reusing its footage or audio requires separate rights.

Keep working downloads and user footage outside Git. Import a short reusable excerpt of owned footage with notes that name the original and its source range. Use MP4 or WebM for clips and WAV or MP3 for sound when you want broad browser playback.

```sh
uv run --locked python -m editing_library import-asset clip /path/to/boot.mp4 \
  --owned --title 'Old PC boots' --tags 'boot, hardware, wide'
uv run --locked python -m editing_library import-asset sound /path/to/click.wav \
  --title 'Soft key click' --url 'https://example.org/asset' \
  --license CC0 --license-url 'https://creativecommons.org/publicdomain/zero/1.0/' \
  --tags 'typing, quiet'
```

Use the real asset URL in the second command. Give `--credit` for licenses other than CC0 or public domain. The importer checks the file with FFprobe and copies it into the local library. The canonical URL and file hash catch repeat imports from renamed files. An archive or alternate encode may have a different hash, so check similar entries with `find` before downloading.

## Finish and review

Summarize the work in a local Markdown file. Include the date window, sources checked, catalog IDs, useful new findings, duplicate or skipped decisions, unresolved gaps, and any editing rule you tested. Use the same library on the next run.

```sh
uv run --locked python -m editing_library finish --title 'Editing library review' \
  --notes .library/run-summary.md
xdg-open .library/review/index.html
```

The review page opens from disk. Search by title, tags, or notes. Filter by kind and status. Play saved clips or sounds, open their source pages, and inspect earlier run notes. Use **Open local file** if the browser cannot play a codec. The JSON export contains the catalog and run notes. For Markdown review, open an individual run note from the page.

Write confirmed preferences in `.library/style-rules.md`. For each rule, record the before and after decision, what improved, and a project link or timestamp. Refresh the page with `review` after a manual change. A recurring run, if requested later, can use the same instruction, source configuration, and data directory.
