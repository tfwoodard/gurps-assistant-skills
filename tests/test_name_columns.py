"""Tests for entry_text.with_name_columns and convert_traits.py's `name_columns`: a run of names set
in columns with no header, read as a list down each column. The names are invented.

Run: python -m unittest discover tests
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'gurps-import', 'scripts'))
import convert_traits  # noqa: E402
import entry_text  # noqa: E402
from test_text_tables import tight  # noqa: E402

ROWS = [['Call Heron', 'Lift Fog', 'Still Water'],
        ['Calm Eel', 'Mend Net', 'Tide Sense'],
        ['Dry Wick', 'Reed Voice', 'Wake Gull']]


def names(rows=ROWS, x=(60, 130, 200)):
    return [tight(300.0 + 11 * k, [(x[c], t) for c, t in enumerate(r) if t]) for k, r in enumerate(rows)]


def read(lines, lines_in_run=3):
    report = {'errors': []}
    spec = {'entry': 'rules/marsh-lore', 'page': 10, 'first': 'Call Heron', 'lines': lines_in_run}
    return entry_text.with_name_columns(lines, report, 'rules/marsh-lore', [spec]), report


class NameColumnsTest(unittest.TestCase):
    def test_the_names_are_read_down_each_column_in_turn(self):
        out, report = read(names())
        self.assertEqual(report['errors'], [])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['block']['items'], ['Call Heron', 'Calm Eel', 'Dry Wick', 'Lift Fog', 'Mend Net',
                                                    'Reed Voice', 'Still Water', 'Tide Sense', 'Wake Gull'])
        self.assertEqual(report['name_columns'], [{'entry': 'rules/marsh-lore', 'page': 10, 'columns': 3, 'names': 9}])

    def test_a_line_short_of_a_name_or_a_name_out_of_line_is_refused_and_left_as_it_was(self):
        rows = [r[:] for r in ROWS]
        rows[2][2] = ''
        lines = names(rows)
        out, report = read(lines)
        self.assertEqual(out, lines)
        self.assertIn("line 3 gives 2 names, not 3: 'Dry Wick Reed Voice'", report['errors'][0])
        lines = names()
        lines[1] = tight(311.0, [(60, 'Calm Eel'), (138, 'Mend Net'), (200, 'Tide Sense')])
        _, report = read(lines)
        self.assertIn('the names of column 2 do not share a left edge', report['errors'][0])

    def test_a_run_the_plan_names_that_is_not_there_is_an_error(self):
        out, report = read(names()[1:])
        self.assertIn("the names in columns from 'Call Heron': no such line", report['errors'][0])

    def test_the_converter_reads_the_runs_the_plan_names_in_their_entry(self):
        p_lines = [dict(l, page=10, column='left') for l in names()]
        head = dict(p_lines[0], text='MARSH LORE', words=[['MARSH', 60, 90], ['LORE', 95, 115]], size=20.0, heading=2,
                    baseline=280.0, bold=True, spans=[{'text': 'MARSH LORE', 'size': 20.0, 'bold': True, 'italic': False}])
        plan = {'source': 'ML', 'chapter': 'ch8', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [], 'sections': [],
                'name_columns': [{'entry': 'rules/marsh-lore', 'page': 10, 'first': 'Call Heron', 'lines': 3}]}
        entries, report = convert_traits.convert_chapter({'lines': [head] + p_lines, 'regions': []}, plan)
        self.assertEqual(report['errors'], [])
        lore = dict(entries)['rules']
        self.assertEqual([b['type'] for b in lore['content']], ['list'])
        plan['name_columns'][0]['entry'] = 'rules/fen-lore'
        _, report = convert_traits.convert_chapter({'lines': [head] + p_lines, 'regions': []}, plan)
        self.assertIn('plan name_columns: rules/fen-lore matches no entry of the chapter', report['errors'])


if __name__ == '__main__':
    unittest.main()
