---
name: yt-edit-research
description: Run the local YouTube editing research and media library. Use to find recent editing techniques or updates, study creator sequences with timestamps, source reusable clips and sounds, or archive and review a library run.
---

# YouTube editing research

Read [the workflow](../../../docs/workflow.md) for the commands and evidence format. Read [editing rules](../../../docs/editing-rules.md) and `.library/style-rules.md` if it exists when evaluating a technique for this channel. Follow the requested scope. A full run covers fresh research and a genuine media gap.

1. Run `uv run --locked python -m editing_library scan --days 30`. Read the fresh results, the candidate queue, and the last run summary. Look for a gap in the current edit or an unstudied reference. Resume a queued item if it is still useful.
2. Query current public sources for that gap. Use original releases or creator uploads. Compare release dates, actual publication dates, and claim scope. Check `seen URL` before deeper work and `find` for a mirror or previously tested idea. A known source can support a comparison. Its old finding must not count as a new one.
3. Study the relevant seconds of a reference. Record what the viewer sees, what they hear, and the cut or hold that changes the experience. If you can verify only captions or chapters, record that limit in the entry. Save verified observations with `study` and the source timestamp. Use `skip` with a reason for irrelevant candidates.
4. Search saved media first, then look for fresh items that fill an actual shot or sound gap. For owned footage, save a short segment with the source filename and time range. For other material, check the specific file page and license. Save media with `import-asset` only when you have a playable local file and can give its provenance. A link without a verified downloadable file remains a candidate.
5. Test a repeatable idea on an edit when the user provides or authorizes the source material. Compare one change at a time. Save observed differences with the draft paths or timestamps. Promote a rule to local style notes when a test supports it or the user prefers it. Keep tentative ideas in the run notes.
6. Run `finish` with the summary. Give the user the local review page so they can inspect entries, play assets, and open the evidence. State any gap left by an unavailable source or unverified claim.
