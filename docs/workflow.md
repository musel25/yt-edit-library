# How to run the library

Open this checkout in Codex or Claude Code. Give the agent the draft or source footage and ask it to **run the editing workflow**. Use this runbook to inspect or repeat any step by hand.

## Start with the edit

1. **Write the viewer promise.** State what the viewer will understand or see. Name the shot, result, or demonstration that delivers it. For a technical explainer, make a short list of what the viewer hears, what they see, and what supports each claim. For an experiment or build, review what happened and let the strongest result shape the story.
2. **Choose useful moments.** Record the filename and the start and end times of each useful take. Keep the best explanation, attempt, failure, reaction, and result as applicable. Use a transcript to find speech, then watch and listen to confirm the take.
3. **Make or inspect a playable rough cut.** Put the narration and the footage in order. Use simple placeholders for missing material. Watch the cut from start to finish. Check whether each scene gives the viewer the information they need for the next one.
4. **Research a decision in the cut.** Record the draft version and time. Write a question you can test, such as *Can a viewer read both benchmark values on a phone?* Search the catalog and candidate queue before looking for a new reference. Search for stock media only when you can name the missing shot or sound.
5. **Test and review.** Compare one change at a time. Keep each version. Record the time and the observed difference. Ask a viewer who has no project context what the opening promises and what the demo showed. If you review it yourself, record that limit.
6. **Finish the approved cut.** Resolve story and clarity notes before the final graphics, sound, and captions. Play the export on a phone. Check the demo text, speech, and caption timing.
7. **Learn from the release.** If data is available, use the first 30 seconds and any dips or spikes to choose the next test. Review the picture and sound at those times. Record a possible explanation for a change in retention and what to test.

Keep one working note with the viewer promise, source filenames and ranges, draft paths, and decisions that are still open. Save it with the drafts under `.library/`.

## Review the current draft

When you have a playable draft, save `.library/current-edit.json`. If you use `--data-dir`, save `current-edit.json` in that directory. Copy the draft and optional Markdown working note into the same library directory or a subdirectory. Use paths relative to the library directory. Keep unpublished drafts, manifests, and notes out of Git.

```json
{
  "title": "Read the benchmark result",
  "promise": "See which run finished first and how you can tell.",
  "version": "v02",
  "draft": "edits/benchmark/v02.mp4",
  "notes": "edits/benchmark/working-notes.md",
  "decisions": [
    {
      "at": 14,
      "question": "Can you read both values while the narration explains the result?",
      "references": [31]
    }
  ]
}
```

Use a playable MP4 or WebM for `draft`. Set `at` to the number of whole seconds from the start of the current draft. Replace `31` with the relevant catalog ID. Use an empty `references` list when the decision has no catalog entry. Omit `notes` if you have no working note. Use an empty `decisions` list when there are no open decisions.

Run `uv run --locked python -m editing_library review` or use `finish` after a run. Open `.library/review/index.html` from disk. Use a decision's time link to go to that moment. Use the reference links to read the evidence. Update the manifest when the current version or its decision times change.

## Run research or feed maintenance

For research without footage, start with the question the user wants to answer. Look for a technique or asset that serves that question. Record what to try when footage is available. You can use the catalog and run notes without setting a current draft.

Run a feed scan on request. Use the queue to choose material that can improve an edit or change a tool you use.

```sh
uv run --locked python -m editing_library scan --days 30
uv run --locked python -m editing_library find --status candidate
uv run --locked python -m editing_library seen 'https://youtu.be/8c6JZ18W0Bo?t=20'
```

`scan` reads the configured Atom feeds. `new` contains entries created in this scan. Each feed reports counts for new, seen, and out-of-window entries. If a feed fails, the result includes its error. The other feeds still run. Retry the failed source in a later scan. A source without a usable date or link stays out of the feed results. The first scan queues the baseline reference videos once, including older ones.

The default window is 30 days. The program uses the publication date if the feed supplies one, and the update date otherwise. Keep the date and link to the original release when you record a software update. Give different versions their own source links. Group releases that describe the same practical change in the run summary. Use `find` to identify mirrors and repeated advice that has a different URL.

Before reviewing or downloading an item, look up its URL with `seen`. A `null` result means the URL is new to this library. For a clip or sound that can fill a gap, record its original asset page first. Add a preview or download only from a source that allows reuse for the project. This command creates a candidate in the local catalog.

```sh
uv run --locked python -m editing_library record clip 'https://example.org/clip' \
  --title 'Example clip candidate' --tags 'boot, hardware'
```

The URL above is an example. In a real run use the original source page for the item. A record with `candidate` status is still in the queue. `reviewed`, `saved`, and `skipped` records preserve the outcome for future runs.

## Record the evidence

Use the creator's original video for the study. Inspect the picture and sound at the hook, the first demo, and the payoff as relevant. Captions help locate sections. Check footage before making a claim about visual timing. Keep notes short and specific.

Include these details in a study note.

- **Timestamp and source link** for each useful section.
- **Picture and audio.** What is visible, what is audible, and the order in which each changes.
- **Technique and test.** Name the part of the edit to change and what you expect to observe. Give the draft version and time if available.
- **Limits.** State which details come from a transcript, a chapter title, or a written account.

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

Summarize the work in a local Markdown file. For an active edit, give the draft versions, the timestamp of each test, what changed, and what still needs review. Include sources, catalog IDs, duplicate or skipped items, and unresolved gaps. For a feed run, include the date window and any feed errors. Record when a run yields nothing useful. Use the same library on the next run.

```sh
uv run --locked python -m editing_library finish --title 'Editing library review' \
  --notes .library/run-summary.md
xdg-open .library/review/index.html
```

The review page opens from disk. Below the current draft, search the catalog by title, tags, or notes. Filter by kind and status. Play saved clips or sounds, open their source pages, and inspect earlier run notes. Use **Open local file** if the browser cannot play a codec. The JSON export contains the catalog and run notes. For Markdown review, open an individual run note from the page.

Write confirmed preferences in `.library/style-rules.md`. For each rule, record the before and after decision, what improved, and a project link or timestamp. Refresh the page with `review` after a manual change. A recurring run, if requested later, can use the same instruction, source configuration, and data directory.
