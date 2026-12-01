---
name: yt-edit-research
description: Run the local YouTube editing workflow, study creator sequences with timestamps, source reusable media, or maintain the research catalog.
---

# YouTube editing research

Read [the workflow](../../../docs/workflow.md) for the commands and evidence format. Read [editing rules](../../../docs/editing-rules.md) and `.library/style-rules.md` if it exists. Use the same `.library/` across runs.

## Active edit

1. Write the viewer promise and name the shot, result, or demonstration that delivers it. For a build or experiment, inspect the footage first and let the result shape the promise.
2. Select useful moments. Record the filename and source time range. Use transcripts to find lines. Watch and listen before choosing a take.
3. Make or inspect a playable rough cut. Use simple placeholders for missing material. Watch the draft in order and identify the strongest problem with story, clarity, or sound. Record its draft version and time.
4. Check the queue and search for evidence that will help resolve that problem. Use the source checks below. Search saved media before looking for material to fill a specific gap. For owned footage, keep the original filename and time range. For other media, check the file page and license. Use `import-asset` for a playable file with verified provenance.
5. Compare one change at a time. Save the two draft versions, time in each cut, and observed difference. Record who reviewed the drafts and any test limits. Keep open questions and catalog links in `current-edit.json`. Fix story and clarity before finishing graphics, sound, and captions. Use post-release data if it is available and in scope.
6. Run `finish` with the summary and link the review page. Report what changed, what you verified, and what still needs a decision. Add confirmed preferences to `.library/style-rules.md` with the edit and time that support them.

## Research and feed maintenance

For a research-only run, start with the user's question and check the saved catalog and queue. Record what to try when footage is available. Run `uv run --locked python -m editing_library scan --days 30` for feed maintenance on request. Check new candidates for relevance and group releases that describe the same practical change in the run summary. Report feed failures and any useful findings with `finish`.

Use original creator uploads or release notes. Check `seen URL` and use `find` for mirrors or repeated ideas. Record source dates for software updates. Study the relevant part of each reference. Record what the viewer sees and hears, the cut or hold, and the source timestamp. If only captions, chapters, or written accounts are available, state what they verify. Save supported observations with `study` and mark unsuitable candidates with `skip` and a reason.
