"""Tests for convert_traits.py's lists of traits in groups, with pointers to them: a group's name
over traits set smaller (each with its cost line in the same size), a trait holding examples set the
same way, a name over a single "See ..." line, and an advert left out by its place on the page.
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
from test_convert_traits import Page  # noqa: E402


def member(p, name, cost):
    """A group's trait: its name and its cost, both at 11 points, read as one heading."""
    p.line(name, size=11.0, heading=4, bold=True)
    p.line(cost, size=11.0, heading=4, bold=True, right=True, gap=13.0)


def gifts():
    p = Page()
    p.line('THE GIFTS', size=20.0, heading=2, bold=True)
    p.para('Every gift, in order.')
    p.name('Eel Friend')
    p.cost('5 points/level')
    p.para('Netting and Swimming.')
    p.name('Lamp Gifts*')                         # a group: no cost, its traits set smaller
    p.para('Two gifts for those who keep', 'the lamps.')
    member(p, 'Wick Sense*', '10 points/level')
    p.para('Wick Trimming and Lamp Lore.')
    member(p, 'Oil Eye', '5 points/level')
    p.para('Oil Pressing.')
    p.name('Oil Eye')                             # named again where the alphabet puts it
    p.para('See Lamp Gifts (p. 10).')
    p.name('Reed Weaver')                         # a trait at the list's own size closes the group
    p.cost('5 points/level')
    p.para('Basketry.')
    p.name('Tide Caller')                         # a pointer to a trait the chapter does not write up
    p.para('See Marsh Lore (p. 40).')
    p.line('FLAWS', size=20.0, heading=2, bold=True)
    p.name('Marsh Dread')                         # a trait with a cost, over its examples
    p.cost('Variable')
    p.para('You fear some part of the marsh.')
    p.line('Examples of Marsh Dread', size=14.0, heading=3, bold=True)
    member(p, 'Fog Dread', '-5 points/level')
    p.para('In fog, -1 per level.')
    p.at(y=700.0)
    p.line('Buy the next book!', size=15.0, heading=2, bold=True)    # an advert across the foot
    p.line('It has more gifts.', size=11.0)
    return {'lines': p.lines, 'regions': []}


PLAN = {'source': 'ML', 'chapter': 'ch1', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
        'sections': [{'heading': 'The Gifts', 'page': 10,
                      'traits': {'category': 'advantages', 'kind': 'gift', 'marks': {'*': 'odd'},
                                 'members': {'name_size': 11.0}, 'pointers': True}},
                     {'heading': 'Flaws', 'page': 10,
                      'traits': {'category': 'disadvantages', 'kind': 'flaw', 'members': {'name_size': 11.0}}}],
        'not_traits': [{'page': 10, 'text': 'Examples of Marsh Dread'}],
        'leave_out_areas': [{'page': 10, 'top': 680, 'why': 'an advert'}]}


class TraitGroupsTest(unittest.TestCase):
    def setUp(self):
        self.entries, self.report = convert_traits.convert_chapter(gifts(), json.loads(json.dumps(PLAN)))
        self.by = {f'{c}/{e["slug"]}': e for c, e in self.entries}

    def test_a_group_is_an_entry_its_traits_add_to_and_are_read_under(self):
        self.assertEqual(self.report['errors'], [])
        g = self.by['advantages/lamp-gifts']
        self.assertEqual(g['fields'], {'kind': 'gift', 'odd': True, 'printed_name': 'Lamp Gifts*', 'group': True})
        self.assertEqual(g['content'][0]['text'], 'Two gifts for those who keep the lamps.')
        w = self.by['advantages/wick-sense']
        self.assertEqual((w['name'], w['section'], w['fields']['cost'], w['fields']['odd']),
                         ('Wick Sense', 'Lamp Gifts', '10 points/level', True))
        self.assertEqual(w['relations'], [{'role': 'adds-to', 'to': 'advantages/lamp-gifts'}])
        self.assertEqual(w['content'][0]['text'], 'Wick Trimming and Lamp Lore.')
        self.assertNotIn('relations', self.by['advantages/reed-weaver'])       # after the group closed
        self.assertEqual(self.report['trait_groups'][0], {'group': 'advantages/lamp-gifts', 'page': 10,
                                                          'members': ['Wick Sense', 'Oil Eye']})

    def test_a_pointer_takes_list_after_its_slug_and_adds_to_the_write_up_of_its_name(self):
        p = self.by['advantages/oil-eye-list']
        self.assertEqual((p['name'], p['fields']['see']), ('Oil Eye', 'See Lamp Gifts (p. 10).'))
        self.assertEqual(p['relations'], [{'role': 'adds-to', 'to': 'advantages/oil-eye'}])
        self.assertEqual(self.by['advantages/oil-eye']['fields']['cost'], '5 points/level')
        # a pointer to something the chapter does not write up keeps its own slug, and is listed
        self.assertEqual(self.by['advantages/tide-caller']['fields']['see'], 'See Marsh Lore (p. 40).')
        self.assertIn({'entry': 'advantages/tide-caller', 'see': 'See Marsh Lore (p. 40).'}, self.report['pointers'])

    def test_a_trait_with_a_cost_holds_the_examples_set_smaller_under_it(self):
        d = self.by['disadvantages/marsh-dread']
        self.assertEqual(d['fields']['cost'], 'Variable')
        self.assertNotIn('group', d['fields'])
        self.assertIn('Examples of Marsh Dread', [b.get('text') for b in d['content']])
        f = self.by['disadvantages/fog-dread']
        self.assertEqual((f['section'], f['fields']['cost']), ('Marsh Dread', '-5 points/level'))
        self.assertEqual(f['relations'], [{'role': 'adds-to', 'to': 'disadvantages/marsh-dread'}])

    def test_lines_in_a_leave_out_area_are_left_out_with_its_reason(self):
        out = [x for x in self.report['left_out'] if x['why'] == 'an advert']
        self.assertEqual([x['text'] for x in out], ['Buy the next book!', 'It has more gifts.'])
        self.assertFalse(any('next book' in json.dumps(e) for _, e in self.entries))

    def test_without_the_options_a_group_and_a_pointer_are_errors_as_before(self):
        plan = json.loads(json.dumps(PLAN))
        for s in plan['sections']:
            s['traits'].pop('members')
            s['traits'].pop('pointers', None)
        _, report = convert_traits.convert_chapter(gifts(), plan)
        self.assertTrue(any("'Lamp Gifts' has no cost line" in e for e in report['errors']), report['errors'])
        self.assertTrue(any("'Tide Caller' has no cost line" in e for e in report['errors']), report['errors'])
        plan['leave_out_areas'] = [{'page': 11, 'top': 0, 'why': 'an advert'}]
        _, report = convert_traits.convert_chapter(gifts(), plan)
        self.assertTrue(any('leave_out_areas: no line on p11' in e for e in report['errors']))


if __name__ == '__main__':
    unittest.main()
