"""pdf_layout.py sets a picture's caption aside when the plan names it (--captions), so it neither
joins the columns' lines beside it nor starts a section in a heading's face; and it reads a raised
mark (a trademark sign after a title) as part of the line it ends; and it parts words where the
face changes at a gap narrower than a word space (a space the book left out). The page is invented
and drawn here.

Run: python -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    HAVE_LIBS = True
except ImportError:  # pragma: no cover
    HAVE_LIBS = False

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'gurps-import', 'scripts')


def draw_page(path):
    """Two columns of body text. A picture sits across the gutter, between rows 6 and 14 (it is
    drawn as a grey square: only its caption matters here); its caption, in the bold oblique face
    the headings use, is set under it on row 15's baseline, between the columns' lines on that row.
    Lower in the left column, a heading in that face over its text, and a title in large type
    ending in a small trademark sign whose top is level with the title's capitals."""
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    cols = (50, 310)
    row = lambda k: h - 100 - 11 * k

    def body(x, rows, text):
        c.setFont('Helvetica', 9)
        for k in rows:
            c.drawString(x, row(k), text)

    body(cols[0], range(0, 6), 'Keepers trim the wicks at dusk and dawn.')
    body(cols[1], range(0, 6), 'Gulls circle the tower all the long day.')
    body(cols[0], range(6, 30), 'Keepers trim the wicks.')
    body(cols[1], range(6, 30), '              Gulls circle the tower.')
    c.setFillGray(0.6)
    c.rect(170, row(14) + 4, 210, 80, stroke=0, fill=1)
    c.setFillGray(0)
    c.setFont('Helvetica-BoldOblique', 14)
    c.drawCentredString(275, row(15), 'Tide Lantern')
    c.drawString(cols[0], row(32), 'Salt Marsh')
    body(cols[0], range(33, 38), 'The marsh floods at the spring tide.')
    c.setFont('Helvetica-Bold', 18)
    c.drawString(cols[1], row(32), 'Lamp Oil')
    end = cols[1] + c.stringWidth('Lamp Oil', 'Helvetica-Bold', 18)
    c.setFont('Helvetica-Bold', 10)
    c.drawString(end, row(32) + 13 - 7.2, '™')        # its top level with the capitals' tops
    body(cols[1], range(33, 38), 'Whale oil burns the brightest.')
    # italics running into roman with no space, only a gap narrower than a word space
    c.setFont('Helvetica-Oblique', 9)
    c.drawString(cols[0], row(40), 'Lie face-up.')
    end = cols[0] + c.stringWidth('Lie face-up.', 'Helvetica-Oblique', 9)
    c.setFont('Helvetica', 9)
    c.drawString(end + 1.4, row(40), 'This takes a turn.')
    c.showPage()
    c.save()


@unittest.skipUnless(HAVE_LIBS, 'reportlab is needed to draw the fixture PDF')
class CaptionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pdf = os.path.join(cls.tmp.name, 'page.pdf')
        draw_page(cls.pdf)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_layout(self, *extra):
        out = os.path.join(self.tmp.name, 'layout.json')
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'pdf_layout.py'), self.pdf, '--pages', '1',
                            '--out', out, *extra], capture_output=True, text=True)
        doc = None
        if os.path.exists(out):
            with open(out, encoding='utf-8') as f:
                doc = json.load(f)
        return r, doc

    def test_a_named_caption_is_set_aside_and_the_columns_beside_it_are_read_whole(self):
        r, doc = self.run_layout('--captions', '1=Tide Lantern')
        self.assertEqual(r.returncode, 0, r.stderr)
        captions = [l for l in doc['lines'] if l.get('caption')]
        self.assertEqual([l['text'] for l in captions], ['Tide Lantern'])
        self.assertTrue(captions[0]['aside'])
        self.assertFalse(captions[0].get('heading'))
        self.assertEqual(doc['captions_not_found'], [])
        rest = [l for l in doc['lines'] if not l.get('aside') and not l['furniture']]
        self.assertFalse(any('Tide' in l['text'] for l in rest))
        self.assertEqual({l['column'] for l in rest if l['text'] == 'Keepers trim the wicks.'}, {'left'})
        self.assertEqual(sum(1 for l in rest if l['text'] == 'Keepers trim the wicks.'), 24)
        self.assertEqual(sum(1 for l in rest if l['text'] == 'Gulls circle the tower.'), 24)

    def test_a_heading_in_the_captions_face_stays_a_heading(self):
        r, doc = self.run_layout('--captions', '1=Tide Lantern')
        salt = [l for l in doc['lines'] if l['text'] == 'Salt Marsh']
        self.assertEqual(len(salt), 1)
        self.assertTrue(salt[0]['heading'])
        self.assertFalse(salt[0].get('aside'))

    def test_a_caption_not_found_on_its_page_is_an_error(self):
        r, _ = self.run_layout('--captions', '1=Tide Lantern', '1=Harbour Bell')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("p1 'Harbour Bell'", r.stderr)

    def test_a_raised_mark_ends_the_title_it_touches(self):
        r, doc = self.run_layout()
        self.assertEqual(r.returncode, 0, r.stderr)
        texts = [l['text'] for l in doc['lines']]
        self.assertIn('Lamp Oil™', texts)
        self.assertNotIn('™', texts)

    def test_a_gap_where_the_face_changes_parts_words_though_narrower_than_a_space(self):
        r, doc = self.run_layout()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('Lie face-up. This takes a turn.', [l['text'] for l in doc['lines']])


if __name__ == '__main__':
    unittest.main()
