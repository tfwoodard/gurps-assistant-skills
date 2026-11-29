"""Tests for pdf_layout.py's reading of a page whose text starts up in the head margin: a column's
first line there is text when the column carries straight on under it, and a running head (set off
by space below it) stays page furniture. The page drawn here is invented.

Run: python -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    HAVE_LIBS = True
except ImportError:  # pragma: no cover
    HAVE_LIBS = False

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'skills', 'gurps-import', 'scripts')


@unittest.skipUnless(HAVE_LIBS, 'reportlab is needed to draw the fixture PDF')
class HeadMarginTest(unittest.TestCase):
    def read(self, draw):
        with tempfile.TemporaryDirectory() as d:
            pdf = os.path.join(d, 'page.pdf')
            c = canvas.Canvas(pdf, pagesize=letter)
            draw(c, letter[1])
            c.showPage()
            c.save()
            out = os.path.join(d, 'layout.json')
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'pdf_layout.py'), pdf, '--pages', '1',
                                '--out', out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, encoding='utf-8') as f:
                return json.load(f)['lines']

    def column(self, c, h, x, top, lines):
        y = h - top
        for size, text, right in lines:
            c.setFont('Helvetica-Bold' if size > 10 else 'Helvetica', size)
            if right:
                c.drawRightString(x + 240, y, text)
            else:
                c.drawString(x, y, text)
            y -= 13 if size > 10 else 11

    def test_a_first_line_in_the_head_margin_that_the_column_carries_on_is_text(self):
        body = [(9.5, f'the keeper trims the wick line {n}', False) for n in range(30)]

        def draw(c, h):
            # left: a trait's name up in the margin, its cost set flush right under it
            self.column(c, h, 55, 40, [(14, 'Lamp Friend', False), (11, '5 points/level', True)] + body)
            # right: a paragraph's line up in the margin
            self.column(c, h, 315, 40, body)
        lines = self.read(draw)
        top = [l for l in lines if l['top'] < 0.06 * 792]
        self.assertIn('Lamp Friend', [l['text'] for l in top])
        self.assertIn('the keeper trims the wick line 0', [l['text'] for l in top])
        self.assertEqual([l['text'] for l in lines if l['furniture']], [])

    def test_a_running_head_set_off_by_space_below_it_stays_furniture(self):
        body = [(9.5, f'the keeper trims the wick line {n}', False) for n in range(30)]

        def draw(c, h):
            c.setFont('Helvetica', 9)
            c.drawString(55, h - 38, 'LAMPLIGHTERS')
            self.column(c, h, 55, 70, body)
            self.column(c, h, 315, 70, body)
        lines = self.read(draw)
        head = [l for l in lines if l['text'] == 'LAMPLIGHTERS']
        self.assertEqual([l['furniture'] for l in head], [True])


@unittest.skipUnless(HAVE_LIBS, 'reportlab is needed to draw the fixture PDF')
class FootMarginAndPanelTest(unittest.TestCase):
    def read(self, draw, *args):
        with tempfile.TemporaryDirectory() as d:
            pdf = os.path.join(d, 'page.pdf')
            c = canvas.Canvas(pdf, pagesize=letter)
            draw(c, letter[1])
            c.showPage()
            c.save()
            out = os.path.join(d, 'layout.json')
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'pdf_layout.py'), pdf, '--pages', '1',
                                '--out', out] + list(args), capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, encoding='utf-8') as f:
                return json.load(f)

    def test_a_line_in_the_foot_margin_back_at_the_edge_under_a_set_in_first_line_is_text(self):
        def draw(c, h):
            c.setFont('Helvetica', 9.5)
            for x in (55, 315):
                y = h - 80
                while y > 52:
                    c.drawString(x, y, 'the keeper trims the wick and the lamp')
                    y -= 11
                c.drawString(x + 12, y, 'A new paragraph starts set in')      # its first line, set in
                c.drawString(x, y - 11, 'and its second line dips into the foot.')
            c.drawString(280, 20, '7')
        lines = self.read(draw)['lines']
        foot = [l for l in lines if l['text'].startswith('and its second line')]
        self.assertEqual([l['furniture'] for l in foot], [False, False])

    def test_a_panel_named_one_column_is_read_whole_across_its_blanks(self):
        def draw(c, h):
            c.setFont('Helvetica', 9.5)
            for x in (55, 315):
                for k in range(40):
                    c.drawString(x, h - 60 - 11 * k, 'the keeper trims the wick and the lamp')
            c.rect(60, h - 700, 480, 200, stroke=1, fill=0)
            for k in range(8):
                c.drawString(80, h - 520 - 11 * k, f'Gale {k}')
                c.drawString(350, h - 520 - 11 * k, f'Some spray {k}')
        def rows(doc):
            return sorted({l['text'] for l in doc['lines'] if l.get('box') and 'Gale' in l['text']})
        self.assertEqual(rows(self.read(draw, '--boxes')), [f'Gale {k}' for k in range(8)])
        doc = self.read(draw, '--boxes', '--one-column-boxes', '1.1')
        self.assertEqual(rows(doc), [f'Gale {k} Some spray {k}' for k in range(8)])


if __name__ == '__main__':
    unittest.main()
