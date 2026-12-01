import json
import tempfile
import unittest
import wave
from datetime import date
from http.client import IncompleteRead
from pathlib import Path

from editing_library.discovery import load_sources, scan
from editing_library.library import Library, canonical_url
from editing_library.review import write_review


FEED = b'''<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Recent release</title><link href="https://github.com/example/editor/releases/tag/v2"/><published>2026-11-28T00:00:00Z</published><updated>2026-12-01T00:00:00Z</updated></entry>
<entry><title>Old release</title><link href="https://github.com/example/editor/releases/tag/v1"/><published>2025-01-01T00:00:00Z</published><updated>2026-12-01T00:00:00Z</updated></entry>
</feed>'''


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.library = Library(self.root / 'data')
        self.addCleanup(self.library.close)

    def test_aliases_share_one_record_in_fresh_sessions(self):
        sample = 'https://youtu.be/8c6JZ18W0Bo?t=18&si=abc'
        canonical = 'https://www.youtube.com/watch?v=8c6JZ18W0Bo'
        self.assertEqual(canonical_url(sample), canonical)
        first, created = self.library.record('reference', sample, 'Reference video')
        self.assertTrue(created)
        with Library(self.library.directory) as fresh:
            second, created = fresh.record('reference', canonical, 'Different title')
        self.assertFalse(created)
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(second['title'], 'Reference video')

    def test_urls_preserve_meaningful_query_and_reject_bad_schemes(self):
        self.assertEqual(canonical_url('https://Example.org/search/?page=2&utm_source=x#top'),
                         'https://example.org/search?page=2')
        self.assertEqual(canonical_url('https://www.youtube.com/shorts/8c6JZ18W0Bo'),
                         'https://www.youtube.com/watch?v=8c6JZ18W0Bo')
        with self.assertRaises(ValueError):
            canonical_url('javascript:alert(1)')

    def test_scan_excludes_old_publications_and_does_not_repeat(self):
        config = self.root / 'sources.toml'
        config.write_text('''[[feeds]]
name = "Demo"
kind = "update"
url = "https://github.com/example/editor/releases.atom"
[[baselines]]
title = "Starter reference"
url = "https://youtu.be/8c6JZ18W0Bo"
''')
        sources = load_sources(config)
        first = scan(self.library, sources, days=14, today=date(2026, 12, 1), fetch=lambda _: FEED)
        second = scan(self.library, sources, days=14, today=date(2026, 12, 1), fetch=lambda _: FEED)
        self.assertEqual([entry['title'] for entry in first['new']], ['Starter reference', 'Recent release'])
        self.assertEqual(second['new'], [])
        self.assertEqual(second['feeds'][0]['seen'], 1)
        self.assertEqual(second['feeds'][0]['old'], 1)

    def test_failed_feed_is_reported_and_can_retry(self):
        config = {'feeds': [{'name': 'Demo', 'kind': 'update', 'url': 'https://example.org/feed'}]}
        result = scan(self.library, config, days=14, today=date(2026, 12, 1), fetch=lambda _: b'<broken')
        self.assertTrue(result['feeds'][0]['error'])
        result = scan(self.library, config, days=14, today=date(2026, 12, 1), fetch=lambda _: FEED)
        self.assertEqual(len(result['new']), 1)

    def test_incomplete_http_response_does_not_stop_other_feeds(self):
        broken = 'https://example.org/broken'
        config = {'feeds': [
            {'name': 'Interrupted', 'kind': 'update', 'url': broken},
            {'name': 'Working', 'kind': 'update', 'url': 'https://example.org/working'},
        ]}

        def fetch(url):
            if url == broken:
                raise IncompleteRead(b'<feed')
            return FEED

        result = scan(self.library, config, days=14, today=date(2026, 12, 1), fetch=fetch)
        self.assertIn('IncompleteRead', result['feeds'][0]['error'])
        self.assertEqual(len(result['new']), 1)

    def test_reviewed_and_skipped_history_is_searchable(self):
        first, _ = self.library.record('reference', 'https://example.org/lesson', 'Lesson')
        second, _ = self.library.record('update', 'https://example.org/change', 'Update', '2026-11-30')
        self.library.review_entry(first['id'], 'reviewed', '00:12 The reaction stays on screen.')
        self.library.review_entry(second['id'], 'skipped', 'The update does not affect the workflow.')
        self.assertEqual(self.library.find('reaction')[0]['status'], 'reviewed')
        self.assertEqual(self.library.find(status='skipped')[0]['id'], second['id'])
        self.assertEqual(self.library.find(status='candidate'), [])

    def test_asset_provenance_and_content_deduplication(self):
        sound = self.root / 'test.wav'
        with wave.open(str(sound), 'wb') as writer:
            writer.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            writer.writeframes(bytes(800))
        with self.assertRaises(ValueError):
            self.library.save_asset('sound', sound, title='A sound', url='https://example.org/a')
        original, created = self.library.save_asset('sound', sound, title='A sound',
                                                     url='https://example.org/a', license='CC0',
                                                     license_url='https://creativecommons.org/publicdomain/zero/1.0/',
                                                     tags='boot, click')
        self.assertTrue(created)
        duplicate, created = self.library.save_asset('sound', sound, title='Mirror', owned=True)
        self.assertFalse(created)
        self.assertEqual(duplicate['id'], original['id'])
        self.assertEqual(len(list((self.library.directory / 'media').iterdir())), 1)
        self.assertEqual(self.library.find('boot')[0]['license'], 'CC0')
        with self.assertRaises(ValueError):
            self.library.save_asset('clip', sound, title='Wrong media type', owned=True)
        self.assertEqual(len(self.library.find()), 1)

    def test_import_preserves_candidate_tags(self):
        url = 'https://example.org/sounds/quiet-click'
        candidate, _ = self.library.record('sound', url, 'Quiet click', tags='quiet, boot')
        sound = self.root / 'click.wav'
        with wave.open(str(sound), 'wb') as writer:
            writer.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            writer.writeframes(bytes(800))
        saved, created = self.library.save_asset(
            'sound', sound, title='Quiet click', url=url, license='CC0',
            license_url='https://creativecommons.org/publicdomain/zero/1.0/',
        )
        self.assertTrue(created)
        self.assertEqual(saved['id'], candidate['id'])
        self.assertEqual(self.library.find('boot')[0]['status'], 'saved')

    def test_review_keeps_notes_and_media_safe_to_inspect(self):
        self.library.record('reference', 'https://example.org', '<script>alert(1)</script>')
        self.library.finish('First run', 'Observed a cut at 00:12.')
        page = write_review(self.library)
        self.assertEqual(page.parent, self.library.directory / 'review')
        html = page.read_text()
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', html)
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('First run', html)
        self.assertIn('Observed a cut at 00:12.', html)
        self.assertTrue(json.loads((page.parent / 'catalog.json').read_text())['entries'])

    def test_review_puts_the_draft_and_decisions_before_the_catalog(self):
        source, _ = self.library.record('reference', 'https://example.org/crop', 'Crop a result')
        edit = self.library.directory / 'edits' / 'demo'
        edit.mkdir(parents=True)
        (edit / 'cut #2.mp4').touch()
        (edit / 'notes.md').touch()
        (self.library.directory / 'current-edit.json').write_text(json.dumps({
            'title': 'Compare <two> results', 'promise': 'Read both values', 'version': 'v02',
            'draft': 'edits/demo/cut #2.mp4', 'notes': 'edits/demo/notes.md',
            'decisions': [{'at': 74, 'question': 'Can you read both values?', 'references': [source['id']]}],
        }))

        html = write_review(self.library).read_text()
        self.assertLess(html.index('Compare &lt;two&gt; results'), html.index('id="entries"'))
        self.assertIn('Read both values', html)
        self.assertIn('v02', html)
        self.assertIn('src="../edits/demo/cut%20%232.mp4"', html)
        self.assertIn('href="../edits/demo/cut%20%232.mp4#t=74"', html)
        self.assertIn('01:14', html)
        self.assertIn('Can you read both values?', html)
        self.assertIn('href="#item-1"', html)
        self.assertIn('href="../edits/demo/notes.md"', html)

    def test_review_reports_an_invalid_draft_path_and_still_exports_the_catalog(self):
        self.library.record('reference', 'https://example.org/lesson', 'Existing library item')
        (self.root / 'outside.mp4').touch()
        (self.library.directory / 'current-edit.json').write_text(json.dumps({
            'title': 'A cut', 'promise': 'See a result', 'version': 'v01',
            'draft': '../outside.mp4', 'decisions': [],
        }))

        html = write_review(self.library).read_text()
        self.assertIn('Current edit unavailable', html)
        self.assertNotIn('src="../../outside.mp4"', html)
        self.assertIn('Existing library item', html)

    def test_review_can_recover_from_invalid_unicode_in_the_current_edit(self):
        (self.library.directory / 'cut.mp4').touch()
        (self.library.directory / 'current-edit.json').write_text(json.dumps({
            'title': '\ud800', 'promise': 'See a result', 'version': 'v01', 'draft': 'cut.mp4',
        }))

        page = write_review(self.library)
        self.assertIn('Current edit unavailable', page.read_text())
        self.assertTrue((page.parent / 'catalog.json').is_file())
