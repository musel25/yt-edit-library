---
name: yt-edit-research
description: Use when researching YouTube editing techniques, studying creator references, finding reusable clips or sounds, or maintaining the local discovery catalog.
---

# YouTube editing research

Read [the workflow](../../../docs/workflow.md) for the commands and evidence format. Read [editing rules](../../../docs/editing-rules.md) and `.library/style-rules.md` if it exists. Use the same `.library/` across runs. Work on source footage, the timeline, and production exports in `yt_edit`.

## Research for an edit or topic

1. Start with the question. For an edit, use the draft version and time if available. Inspect the relevant moment when the user provides it.
2. Search the existing catalog and queue first. Check `seen URL` and use `find` for mirrors and repeated ideas before adding a new source.
3. Study the relevant part of each original reference. Record what the viewer sees and hears, the cut or hold, and the source timestamp. If you have only captions, chapters, or a written account, state what they verify. Use `study` for supported findings and `skip` with a reason for unsuitable candidates.
4. For a clip or sound, verify the specific file and reuse terms. For owned footage, keep the filename and source time range. Use `import-asset` for a playable file with verified provenance.
5. Run `finish` and link the review page. For an edit, return the catalog IDs, source times, and one specific change to try. Record test results when the edit has supplied them. Save confirmed preferences in `.library/style-rules.md` with the edit and time that support them.

## Feed maintenance

Run `uv run --locked python -m editing_library scan --days 30` on request. Use original creator uploads or release notes. Record source dates for software updates. Check new candidates for relevance and group releases that describe the same practical change in the run summary. Report feed failures and any useful findings with `finish`.
