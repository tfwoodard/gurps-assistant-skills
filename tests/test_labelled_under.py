"""Tests for convert_traits.py's notes on another book's traits with modifiers of their own: the
labelled paragraphs under the headings a plan names ("New Special Enhancements") become entries of
their own (`labelled_under`), a note on a group of traits that prints no cost line is read with
none (`no_cost_names`), and a table whose two header lines are both set as headings is read whole.
Every trait, name and page here is invented.

Run: python -m unittest discover tests
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'gurps-import', 'scripts'))
sys.path.insert(0, HERE)
import convert_traits  # noqa: E402
import entry_text  # noqa: E402
from test_convert_traits import Page  # noqa: E402
from test_text_tables import SIZE, line  # noqa: E402


def labelled(p, label, rest, indent=12.0):
    l = p.line(f'{label}: {rest}', indent=indent)
    l['spans'] = [{'text': f'{label}:', 'size': 9.5, 'bold': False, 'italic': True},
                  {'text': f' {rest}', 'size': 9.5, 'bold': False, 'italic': False}]
    return l


def subheading(p, text):
    return p.line(text, size=11.0, heading=4, bold=True, gap=15.0)


def notes():
    p = Page()
    p.line('EXISTING GIFTS', size=20.0, heading=2, bold=True)
    p.para('Notes on the gifts of the first book.')
    p.name('Tide Sense')
    p.cost('see p. M12')
    p.para('Tides run in every marsh.')
    subheading(p, 'New Special Enhancements')
    p.para('Some tides run deep.')                       # before the first label: the note's
    labelled(p, 'Deep', 'You feel the deep tides. +20%.')
    labelled(p, 'Aware', 'You stay aware of the tide. +10%.')
    p.para('Both suit sailors.')                         # after a label: it goes on
    subheading(p, 'Powering Up')
    labelled(p, 'Swimmers', 'Tide Sense suits them.')    # a label under another heading: the note's
    p.name('Fog Sight')
    p.cost('see p. M14')
    p.para('Fog hides the marsh.')
    subheading(p, 'New Special Limitation')
    labelled(p, 'Aware', 'Only when you are awake. -10%.')
    p.name('Lamp Gifts')                                 # a note on a group: no cost line
    p.para('Notes on every lamp gift.')
    subheading(p, 'New Special Enhancement')
    labelled(p, 'Glow', 'Your lamp glows. +5%.')
    return {'lines': p.lines, 'regions': []}


PLAN = {'source': 'ML', 'chapter': 'ch2', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
        'sections': [{'heading': 'Existing Gifts', 'page': 10, 'traits': {'category': 'advantages', 'kind': 'advantage'}}],
        'no_cost_names': [{'page': 10, 'text': 'Lamp Gifts'}],
        'labelled_under': {'category': 'modifiers',
                           'headings': {'New Special Enhancements': 'enhancement', 'New Special Enhancement': 'enhancement',
                                        'New Special Limitation': 'limitation'}}}
TAKEN = {'modifiers': {'glow': ('ML1', 'ch2')}}


def convert(plan=PLAN):
    return convert_traits.convert_chapter(notes(), json.loads(json.dumps(plan)), TAKEN)


class LabelledUnderTest(unittest.TestCase):
    def setUp(self):
        self.entries, self.report = convert()
        self.by = {f'{c}/{e["slug"]}': e for c, e in self.entries}

    def test_each_labelled_paragraph_under_a_named_heading_is_a_modifier_of_the_note(self):
        self.assertEqual(self.report['errors'], [])
        deep = self.by['modifiers/deep']
        self.assertEqual((deep['name'], deep['section'], deep['fields']),
                         ('Deep', 'Tide Sense', {'kind': 'enhancement', 'special_to': 'Tide Sense'}))
        self.assertEqual(deep['relations'], [{'role': 'adds-to', 'to': 'advantages/tide-sense'}])
        self.assertEqual([b['text'] for b in deep['content']], ['You feel the deep tides. +20%.'])
        aware = self.by['modifiers/aware-tide-sense']
        self.assertEqual([b['text'] for b in aware['content']],
                         ['You stay aware of the tide. +10%.', 'Both suit sailors.'])
        limit = self.by['modifiers/aware-fog-sight']
        self.assertEqual(limit['fields']['kind'], 'limitation')

    def test_the_note_keeps_its_headings_its_opening_and_labels_under_other_headings(self):
        texts = [b['text'] for b in self.by['advantages/tide-sense']['content']]
        self.assertEqual(texts, ['Tides run in every marsh.', 'New Special Enhancements', 'Some tides run deep.',
                                 'Powering Up', '*Swimmers*:  Tide Sense suits them.'])
        self.assertNotIn('modifiers/swimmers', self.by)

    def test_a_shared_name_or_one_the_library_holds_is_named_with_its_trait(self):
        a, b = self.by['modifiers/aware-tide-sense'], self.by['modifiers/aware-fog-sight']
        self.assertEqual((a['name'], a['fields']['printed_name']), ('Aware (Tide Sense)', 'Aware'))
        self.assertEqual(b['name'], 'Aware (Fog Sight)')
        glow = self.by['modifiers/glow-lamp-gifts']
        self.assertEqual((glow['name'], glow['fields']['printed_name']), ('Glow (Lamp Gifts)', 'Glow'))
        self.assertNotIn('version-of', [r['role'] for r in glow['relations']])
        self.assertEqual(sorted(x['name'] for x in self.report['labelled_renamed']),
                         ['Aware (Fog Sight)', 'Aware (Tide Sense)', 'Glow (Lamp Gifts)'])
        self.assertEqual(len(self.report['labelled_under']), 4)

    def test_what_the_library_holds_from_this_chapter_itself_is_no_other_entry(self):
        # the chapter written once and converted again: its own modifiers keep their names
        taken = {'modifiers': {'deep': ('ML', 'ch2'), 'aware-tide-sense': ('ML', 'ch2'), 'glow': ('ML1', 'ch2')}}
        entries, report = convert_traits.convert_chapter(notes(), json.loads(json.dumps(PLAN)), taken)
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(report['errors'], [])
        self.assertEqual(by['modifiers/deep']['name'], 'Deep')
        self.assertNotIn('printed_name', by['modifiers/deep']['fields'])
        self.assertEqual(sorted(x['name'] for x in report['labelled_renamed']),
                         ['Aware (Fog Sight)', 'Aware (Tide Sense)', 'Glow (Lamp Gifts)'])

    def test_a_heading_the_plan_names_that_no_entry_has_is_an_error(self):
        plan = json.loads(json.dumps(PLAN))
        plan['labelled_under']['headings']['New Special Modifiers'] = 'modifier'
        _, report = convert(plan)
        self.assertIn("plan labelled_under: no heading 'New Special Modifiers' in any entry", report['errors'])


class NoCostNamesTest(unittest.TestCase):
    def test_a_named_note_with_no_cost_line_is_read_with_none(self):
        entries, report = convert()
        self.assertEqual(report['errors'], [])
        lamp = next(e for c, e in entries if e['slug'] == 'lamp-gifts')
        self.assertEqual(lamp['fields'], {'kind': 'advantage'})
        self.assertEqual(lamp['content'][0]['text'], 'Notes on every lamp gift.')

    def test_without_the_plan_it_is_refused_and_a_name_not_found_is_an_error(self):
        plan = json.loads(json.dumps(PLAN))
        plan['no_cost_names'] = [{'page': 11, 'text': 'Reed Gifts'}]
        _, report = convert(plan)
        self.assertIn("p10: 'Lamp Gifts' has no cost line under its name; if it is not a trait, list it in the "
                      "plan's not_traits", report['errors'])
        self.assertIn("plan no_cost_names: no trait 'Reed Gifts' with no cost line on p11", report['errors'])


class HeaderOfHeadingsTest(unittest.TestCase):
    def test_a_header_over_two_lines_both_set_as_headings_is_read_whole(self):
        head = [line(200.0, [(60, 'Depth'), (110, 'Boats'), (160, 'Example')], True),
                line(211.0, [(60, '(feet)'), (110, 'lost')], True)]
        for h in head:
            h['heading'] = 7
        rows = [line(222.0, [(60, '1'), (110, '0'), (160, 'Ditch')]),
                line(233.0, [(60, '10'), (110, '2'), (160, 'Channel')]),
                line(244.0, [(60, '100'), (110, '9'), (160, 'Deep pool')])]
        report = {'errors': [], 'questions': []}
        out = entry_text.with_text_tables(head + rows, report, 'rules/depths')
        self.assertEqual(report['errors'], [])
        self.assertEqual(len(out), 1)
        block = out[0]['block']
        self.assertEqual(block['columns'], ['Depth (feet)', 'Boats lost', 'Example'])
        self.assertEqual(block['rows'][2], ['100', '9', 'Deep pool'])


if __name__ == '__main__':
    unittest.main()
