"""pdf_layout.py takes a panel's tint drawn as a gradient (a stack of thick strokes, each touching
the next, each a shade lighter) for no table's stripes: on a page whose text stands on a white
rectangle, the panel is the frame drawn round the gradient, not the white rectangle with the text
above it. The page is invented and drawn here.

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


def draw_page(path, gradient=True):
    """Two columns of text on a white rectangle the size of the text area; under them, across the
    page, a framed panel whose tint is 30 touching strokes, light at the top and darker below (or,
    with gradient=False, every other stroke left out: stripes of one shade), holding a title and
    two lines."""
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    c.setFillGray(1)
    c.rect(50, 80, w - 100, h - 160, stroke=0, fill=1)
    c.setFillGray(0)
    c.setFont('Helvetica', 9)
    for k in range(25):
        c.drawString(50, h - 100 - 11 * k, 'Keepers trim the wicks at dusk.')
        c.drawString(310, h - 100 - 11 * k, 'Gulls circle the tower all day.')
    top, bottom = h - 400, 100
    step = (top - bottom) / 30
    for k in range(30):
        if not gradient and k % 2:
            continue
        c.setStrokeGray(0.95 - 0.01 * k if gradient else 0.8)
        c.setLineWidth(step + 0.2)
        y = top - step * (k + 0.5)
        c.line(55, y, w - 55, y)
    c.setStrokeGray(0)
    c.setLineWidth(2)
    c.rect(50, bottom, w - 100, top - bottom, stroke=1, fill=0)
    c.setFont('Helvetica-Bold', 16)
    c.drawString(70, top - 30, 'Harbour Lights')
    c.setFont('Helvetica', 9)
    c.drawString(70, top - 50, 'Every light in the harbour is lit at dusk.')
    c.drawString(70, top - 61, 'The keeper lights the tower last of all.')
    c.showPage()
    c.save()


@unittest.skipUnless(HAVE_LIBS, 'reportlab is needed to draw the fixture PDF')
class GradientPanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def layout(self, gradient):
        pdf = os.path.join(self.tmp.name, f'page-{gradient}.pdf')
        draw_page(pdf, gradient)
        out = os.path.join(self.tmp.name, 'layout.json')
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'pdf_layout.py'), pdf, '--pages', '1', '--boxes',
                            '--out', out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(out, encoding='utf-8') as f:
            return json.load(f)

    def test_a_gradient_panel_is_its_frame_and_the_text_above_it_is_the_pages(self):
        doc = self.layout(True)
        title = next(l for l in doc['lines'] if l['text'] == 'Harbour Lights')
        self.assertTrue(title.get('box'))
        region = next(r for r in doc['regions'] if r['id'] == title['box'])
        self.assertFalse(region.get('bands'))
        self.assertFalse(any(l.get('box') for l in doc['lines'] if l['text'].startswith(('Keepers', 'Gulls'))))

    def test_stripes_of_one_shade_are_still_a_tables_stripes(self):
        doc = self.layout(False)
        keepers = [l for l in doc['lines'] if l['text'].startswith('Keepers')]
        # the white rectangle with stripes in it is taken for a table's panel, as before
        self.assertTrue(any(r.get('bands') for r in doc['regions']))
        self.assertTrue(keepers)


if __name__ == '__main__':
    unittest.main()
