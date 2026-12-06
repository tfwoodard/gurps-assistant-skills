"""Tests for trait_lists.py: a book's summary tables of its traits, one row a trait, read across the
halves of a page and over a header printed again at the top of each. Everything here is invented.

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
from test_text_tables import line  # noqa: E402


def at(l, column, page=10, heading=None):
    l.update(column=column, page=page)
    if heading:
        l['heading'] = heading
    return l


def chapter():
    """A list of lamps in two halves: left at x 60, right at x 320."""
    L, R = 0, 260
    ls = [at(line(80.0, [(200, 'LAMPS')]), 'full', heading=2),
          at(line(95.0, [(60, 'Kind tells whether a lamp burns oil or gas.')]), 'full', heading=5),
          at(line(110.0, [(60 + L, 'Lamp'), (150 + L, 'Kind'), (190 + L, 'Cost'), (230 + L, 'Page')]), 'left', heading=5),
          at(line(121.0, [(60, 'Tide Lamp'), (152, 'O'), (190, '5'), (232, '12')]), 'left'),
          at(line(132.0, [(60, 'Long Harbour'), (152, 'G'), (190, '10'), (232, '13')]), 'left'),
          at(line(143.0, [(66, 'Beacon')]), 'left'),                                     # its name, set in
          at(line(154.0, [(60, 'Reed Lamp'), (152, 'O'), (190, '-1 or'), (232, '14')]), 'left'),
          at(line(165.0, [(190, '-5')]), 'left'),                                          # its cost runs on
          at(line(176.0, [(60, 'Storm Lantern'), (150, 'O or G'), (190, '8'), (232, '15')]), 'left'),
          at(line(110.0, [(60 + R, 'Lamp'), (150 + R, 'Kind'), (190 + R, 'Cost'), (230 + R, 'Page')]), 'right', heading=5),
          at(line(121.0, [(60 + R, 'Wick Lamp'), (152 + R, 'G'), (190 + R, '2'), (232 + R, '16, 17')]), 'right'),
          at(line(132.0, [(60 + R, 'Moon Lamp'), (152 + R, 'O'), (190 + R, '3'), (232 + R, '18')]), 'right')]
    # "Glass Lamp" printed with its kind run on, no space ("LampG"), reaching over the Kind column
    glass = at(line(143.0, [(60 + R, 'Glass Lamp'), (190 + R, '4'), (232 + R, '19')]), 'right')
    glass['words'][1] = ['LampG', glass['words'][1][1], 152 + R + 4.75]
    glass['text'] = 'Glass LampG 4 19'
    ls.append(glass)
    # a second list, whose header has a line over it naming one column further
    ls += [at(line(200.0, [(200, 'WICKS')]), 'full', heading=2),
           at(line(213.0, [(150, 'Burn')]), 'left', heading=5),
           at(line(222.0, [(60, 'Wick'), (150, 'Hours'), (230, 'Page')]), 'left', heading=5),
           at(line(233.0, [(60, 'Cotton'), (152, '4'), (232, '20')]), 'left'),
           at(line(244.0, [(60, 'Flax'), (152, '6'), (232, '21')]), 'left'),
           at(line(255.0, [(60, 'Reed Pith'), (152, '2'), (232, '22')]), 'left')]
    return {'lines': ls, 'regions': []}


PLAN = {'source': 'ML', 'chapter': 'lists', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
        'lists': [{'heading': 'Lamps', 'page': 10, 'header_starts': 'Lamp', 'name': 'Lamps Table',
                   'about': 'Every lamp: kind, cost, page', 'values': {'Kind': ['O', 'G', 'O or G']},
                   'cells': [{'page': 10, 'text': 'O or G', 'column': 'Kind', 'why': 'wider than its column'}]},
                  {'heading': 'Wicks', 'page': 10, 'header_starts': 'Wick', 'name': 'Wicks Table'}]}


def convert(plan=None, doc=None):
    return convert_traits.convert_chapter(doc or chapter(), json.loads(json.dumps(plan or PLAN)))


class TraitListsTest(unittest.TestCase):
    def test_a_list_is_read_across_the_halves_of_a_page_into_one_table(self):
        entries, report = convert()
        self.assertEqual(report['errors'], [])
        by = {e['slug']: e for _, e in entries}
        e = by['lamps-table']
        self.assertEqual((e['name'], e['fields']), ('Lamps Table', {'printed_name': 'Lamps',
                                                                    'about': 'Every lamp: kind, cost, page'}))
        self.assertEqual(e['content'][0]['text'], 'Kind tells whether a lamp burns oil or gas.')
        table = e['content'][1]
        self.assertEqual(table['columns'], ['Lamp', 'Kind', 'Cost', 'Page'])
        self.assertEqual(table['rows'], [['Tide Lamp', 'O', '5', '12'], ['Long Harbour Beacon', 'G', '10', '13'],
                                         ['Reed Lamp', 'O', '-1 or -5', '14'], ['Storm Lantern', 'O or G', '8', '15'],
                                         ['Wick Lamp', 'G', '2', '16, 17'], ['Moon Lamp', 'O', '3', '18'],
                                         ['Glass Lamp', 'G', '4', '19']])
        self.assertEqual(report['words_split'][0]['into'], ['Lamp', 'G'])
        self.assertEqual(report['folded_keys'][0]['cells'], ['Lamp', 'Kind', 'Cost', 'Page'])

    def test_a_line_over_the_header_names_its_column_further(self):
        entries, report = convert()
        e = next(e for _, e in entries if e['slug'] == 'wicks-table')
        self.assertEqual(e['content'][0]['columns'], ['Wick', 'Burn Hours', 'Page'])
        self.assertEqual(e['content'][0]['rows'][2], ['Reed Pith', '2', '22'])

    def test_a_value_the_plan_does_not_give_a_column_refuses_the_list(self):
        plan = json.loads(json.dumps(PLAN))
        plan['lists'][0]['values']['Kind'] = ['O', 'G']
        entries, report = convert(plan)
        self.assertNotIn('lamps-table', [e['slug'] for _, e in entries])
        self.assertTrue(any("'Storm Lantern': 'O or G'" in e for e in report['errors']), report['errors'])

    def test_a_cell_the_plan_places_wrongly_or_a_row_that_ends_in_no_page_refuses_the_list(self):
        plan = json.loads(json.dumps(PLAN))
        plan['lists'][0]['cells'][0]['page'] = 11
        doc = chapter()
        doc['lines'][-2]['words'][-1][0] = 'twenty'          # Flax's page, misread
        entries, report = convert(plan, doc)
        self.assertEqual([e['slug'] for _, e in entries], [])
        self.assertTrue(any("'O or G' on p11 is in no row" in e for e in report['errors']), report['errors'])
        self.assertTrue(any("the row 'Flax' ends 'twenty', not a page" in e for e in report['errors']), report['errors'])


def counts_chapter():
    """A list of charms and their counts, worked out from another book: no page column, its header
    in bold italics at the text's size (no heading), one count a word."""
    ls = [at(line(80.0, [(200, 'CHARM COUNTS')]), 'full', heading=2),
          at(line(95.0, [(60, 'Each charm and how many charms it needs first.')]), 'full'),
          at(line(110.0, [(60, 'Charm'), (150, 'Kind'), (220, 'Count')], True), 'left'),
          at(line(121.0, [(60, 'Glimmer'), (150, 'Light'), (222, '0')]), 'left'),
          at(line(132.0, [(60, 'Lull'), (150, 'Sleep'), (222, '2')]), 'left'),
          at(line(143.0, [(60, 'Hush'), (150, 'Sound'), (220, 'Varies')]), 'left')]
    return {'lines': ls, 'regions': []}


COUNTS_PLAN = {'source': 'ML', 'chapter': 'counts', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
               'lists': [{'heading': 'Charm Counts', 'page': 10, 'header_starts': 'Charm', 'name': 'Charm Counts',
                          'no_page_column': True}]}


class NoPageColumnTest(unittest.TestCase):
    def test_a_header_in_bold_italics_at_the_texts_size_and_a_list_with_no_page_column(self):
        entries, report = convert(COUNTS_PLAN, counts_chapter())
        self.assertEqual(report['errors'], [])
        table = next(e for _, e in entries if e['slug'] == 'charm-counts')['content'][-1]
        self.assertEqual(table['columns'], ['Charm', 'Kind', 'Count'])
        self.assertEqual(table['rows'], [['Glimmer', 'Light', '0'], ['Lull', 'Sleep', '2'], ['Hush', 'Sound', 'Varies']])

    def test_without_no_page_column_a_last_cell_that_is_no_page_refuses_the_list(self):
        plan = json.loads(json.dumps(COUNTS_PLAN))
        del plan['lists'][0]['no_page_column']
        entries, report = convert(plan, counts_chapter())
        self.assertEqual([e['slug'] for _, e in entries], [])
        self.assertTrue(any("the row 'Hush' ends 'Varies', not a page" in e for e in report['errors']), report['errors'])


EDGE = 380 + 0.5 * 9.5 * 11          # the right edge of the header "Needs Count", set at x 380


def flush(text):
    return (EDGE - 0.5 * 9.5 * len(text), text)


def page_first_chapter():
    """A lamp list whose title is in a frame (read after the page's text), its key in two indented
    paragraphs, then a table: the page first, header names of two words, and a count set flush
    right under a wide header that the needs before it run in under."""
    row = lambda y, *cells: at(line(y, list(cells)), 'full')
    # the key set larger than the rows, so the layout takes it for a heading's size (not bold)
    ls = [at(line(60.0, [(72, 'Burn Time is how long one filling of')]), 'full', heading=4),
          at(line(71.0, [(60, 'oil lasts.')]), 'full', heading=4),
          at(line(82.0, [(72, 'Needs are what a keeper carries.')]), 'full', heading=4),
          at(line(93.0, [(60, 'The count is how many needs.')]), 'full', heading=4),
          at(line(110.0, [(60, 'Page'), (90, 'Lamp Name'), (200, 'Burn Time'), (280, 'Needs'), (380, 'Needs Count')]),
             'full', heading=5),
          row(121.0, (60, '12'), (90, 'Tide Lamp'), (200, '2 hr.'), (280, 'Wick and Glass Chimney'), flush('3')),
          row(132.0, (60, '13'), (90, 'Harbour Lamp'), (200, '4 hr.'), (280, 'Oil Flask and Spare Wick Boxes'), flush('12')),
          row(143.0, (60, '14'), (90, 'Reed Lamp'), (200, '1 hr.'), (280, 'Wick'), flush('12')),
          # needs running on to the edge, the count printed against them with no space
          row(154.0, (60, '15'), (90, 'Moon Lamp'), (200, '3 hr.'), (280, 'Flint, Steels, Wick and Glass#12')),
          row(165.0, (60, '16'), (90, 'Storm Lantern'), (200, '6 hr.'), (280, 'Wick')),
          row(176.0, (60, '17'), (90, 'Signal Lamp'), (200, '2 hr.'), (280, 'Oil Flask'), flush('5')),
          row(187.0, (60, '18'), (90, 'Ferry Lamp'), (200, '5 hr.'), (280, 'Oil/'), flush('2')),
          row(198.0, (280, 'Wax'))]                                       # a cell broken after a slash
    title = at(line(30.0, [(200, 'LAMP LIST')]), 'full', heading=1)
    title['box'] = '10.1'
    return {'lines': ls + [title], 'regions': [{'id': '10.1', 'kind': 'box', 'page': 10, 'bbox': [50, 15, 540, 40]}]}


PAGE_FIRST = {'source': 'ML', 'chapter': 'lamp-list', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
              'boxes': {'10.1': {'leave_out': 'the title, printed in a frame'}},
              'lists': [{'from_start': True, 'page': 10, 'header_starts': 'Page', 'name': 'Lamp List',
                         'columns': ['Page', 'Lamp Name', 'Burn Time', 'Needs', 'Needs Count'], 'page_column': 'Page',
                         'flush_right': ['Needs Count'],
                         'blank': [{'page': 10, 'row': 'Storm Lantern', 'column': 'Needs Count', 'why': 'printed blank'}],
                         'split': [{'page': 10, 'word': 'Glass#12', 'into': ['Glass#', '12'], 'why': 'no space'}]}]}


class PageFirstListTest(unittest.TestCase):
    def test_a_list_with_its_page_first_and_a_count_set_flush_right(self):
        entries, report = convert(PAGE_FIRST, page_first_chapter())
        self.assertEqual(report['errors'], [])
        self.assertEqual([(c, e['slug']) for c, e in entries], [('tables', 'lamp-list')])
        e = entries[0][1]
        self.assertEqual((e['name'], e['page'], e['fields']), ('Lamp List', 10, {}))
        self.assertEqual([b['text'] for b in e['content'] if b['type'] == 'paragraph'],
                         ['Burn Time is how long one filling of oil lasts.',
                          'Needs are what a keeper carries. The count is how many needs.'])
        table = e['content'][-1]
        self.assertEqual(table['columns'], ['Page', 'Lamp Name', 'Burn Time', 'Needs', 'Needs Count'])
        self.assertEqual(table['rows'], [['12', 'Tide Lamp', '2 hr.', 'Wick and Glass Chimney', '3'],
                                         ['13', 'Harbour Lamp', '4 hr.', 'Oil Flask and Spare Wick Boxes', '12'],
                                         ['14', 'Reed Lamp', '1 hr.', 'Wick', '12'],
                                         ['15', 'Moon Lamp', '3 hr.', 'Flint, Steels, Wick and Glass#', '12'],
                                         ['16', 'Storm Lantern', '6 hr.', 'Wick', ''],
                                         ['17', 'Signal Lamp', '2 hr.', 'Oil Flask', '5'],
                                         ['18', 'Ferry Lamp', '5 hr.', 'Oil/Wax', '2']])
        self.assertEqual([s['into'] for s in report['words_split']], [['Glass#', '12']])
        self.assertEqual([(b['row'], b['column']) for b in report['blank_cells']], [('Storm Lantern', 'Needs Count')])
        self.assertEqual([x['why'] for x in report['left_out']], ['the title, printed in a frame'])

    def test_an_empty_cell_the_plan_does_not_name_or_a_header_that_is_not_the_plans_refuses_the_list(self):
        plan = json.loads(json.dumps(PAGE_FIRST))
        plan['lists'][0]['blank'] = []
        plan['lists'][0]['split'][0]['page'] = 11
        entries, report = convert(plan, page_first_chapter())
        self.assertEqual(entries, [])
        self.assertTrue(any("the row 'Storm Lantern' has an empty cell" in e for e in report['errors']), report['errors'])
        self.assertTrue(any("plan split: 'Glass#12' on p11" in e for e in report['errors']), report['errors'])
        # a burn time set wide, its first word well left of the rest: a gap no cell holds
        doc = page_first_chapter()
        tide = doc['lines'][5]
        tide['words'][3][1:] = [185.0, 189.75]
        entries, report = convert(PAGE_FIRST, doc)
        self.assertEqual(entries, [])
        self.assertTrue(any("column 'Burn Time' holds '2 hr.', with a gap wider than a word space after '2'" in e
                            for e in report['errors']), report['errors'])
        plan = json.loads(json.dumps(PAGE_FIRST))
        plan['lists'][0]['cells'] = [{'page': 10, 'text': '2 hr.', 'column': 'Burn Time', 'why': 'set wide'}]
        entries, report = convert(plan, doc)
        self.assertEqual(report['errors'], [])
        plan = json.loads(json.dumps(PAGE_FIRST))
        plan['lists'][0]['columns'][1] = 'Lamp'
        entries, report = convert(plan, page_first_chapter())
        self.assertTrue(any("does not name the plan's column 'Burn Time' next (it has 'Name Burn')" in e
                            for e in report['errors']), report['errors'])


if __name__ == '__main__':
    unittest.main()
