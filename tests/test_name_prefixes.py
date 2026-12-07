"""Tests for convert_traits.py's `prefixes`: a trait list whose names are printed after a word for
what they are ("New Spell: Call Heron"), each read without it and as that kind of trait. The
chapter is invented.

Run: python -m unittest discover tests
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'gurps-import', 'scripts'))
import convert_traits  # noqa: E402
from test_convert_traits import Page  # noqa: E402


def chapter():
    p = Page()
    p.line('MARSH LORE', size=20.0, heading=2, bold=True)
    p.para('Old keepers know a few things', 'the young ones do not.')
    p.name('Reading the Reeds')                    # a heading of the section's text, no trait
    p.para('The reeds bend before a storm.')
    p.name('New Gift: Reed Voice')
    p.cost('10 points')
    p.para('You speak with the reeds.')
    p.name('New Spell: Call Heron')
    p.cost('Regular')
    p.para('A heron comes to you.')
    p.para('Duration: 1 minute.')
    p.name('New Flaw/Gift:')                       # a name set over two lines
    p.name('Fickle Tide')
    p.cost('-5 or 5 points')
    p.para('The tide turns when it likes.')
    p.name('New Rite: Bless Boat')                 # a rite prints no line under its name
    p.para('Walk round the boat three times.')
    return {'lines': p.lines, 'regions': []}


def plan():
    return {'source': 'ML', 'chapter': 'ch8', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
            'not_traits': [{'page': 10, 'text': 'Reading the Reeds'}],
            'sections': [{'heading': 'Marsh Lore', 'page': 10, 'traits': {
                'category': 'advantages', 'kind': 'advantage',
                'prefixes': {'New Gift:': {},
                             'New Spell:': {'category': 'spells', 'kind': 'spell', 'line': 'spell',
                                            'labels': {'Duration': 'duration'}, 'fields_from': 'end'},
                             'New Flaw/Gift:': {'category': 'disadvantages', 'kind': 'disadvantage'},
                             'New Rite:': {'category': 'spells', 'kind': 'rite', 'no_cost_line': True}}}}]}


class NamePrefixTest(unittest.TestCase):
    def setUp(self):
        entries, self.report = convert_traits.convert_chapter(chapter(), plan())
        self.by = {f'{c}/{e["slug"]}': e for c, e in entries}

    def test_each_is_named_without_its_prefix_which_stays_in_its_printed_name(self):
        self.assertEqual(self.report['errors'], [])
        self.assertEqual(sorted(self.by), ['advantages/reed-voice', 'disadvantages/fickle-tide', 'rules/marsh-lore',
                                           'spells/bless-boat', 'spells/call-heron'])
        self.assertEqual(self.by['advantages/reed-voice']['name'], 'Reed Voice')
        self.assertEqual(self.by['advantages/reed-voice']['fields'],
                         {'kind': 'advantage', 'printed_name': 'New Gift: Reed Voice', 'cost': '10 points',
                          'leveled': False})
        self.assertEqual(self.by['disadvantages/fickle-tide']['fields']['printed_name'], 'New Flaw/Gift: Fickle Tide')

    def test_the_prefix_says_what_kind_of_trait_it_is_and_how_it_is_read(self):
        heron = self.by['spells/call-heron']['fields']
        self.assertEqual((heron['kind'], heron['class'], heron['duration']), ('spell', 'Regular', '1 minute.'))
        self.assertEqual(self.by['disadvantages/fickle-tide']['fields']['cost'], '-5 or 5 points')
        rite = self.by['spells/bless-boat']
        self.assertEqual(rite['fields'], {'kind': 'rite', 'printed_name': 'New Rite: Bless Boat'})
        self.assertEqual(rite['content'][0]['text'], 'Walk round the boat three times.')

    def test_the_sections_own_headings_stay_its_text(self):
        texts = [b.get('text') for b in self.by['rules/marsh-lore']['content']]
        self.assertIn('Reading the Reeds', texts)
        self.assertIn('The reeds bend before a storm.', texts)

    def test_a_name_with_no_prefix_is_read_by_the_lists_own_kind(self):
        p = plan()
        p['not_traits'] = []
        entries, report = convert_traits.convert_chapter(chapter(), p)
        self.assertIn("p10: 'Reading the Reeds' has no cost line under its name; if it is not a trait, list it in "
                      "the plan's not_traits", report['errors'])


if __name__ == '__main__':
    unittest.main()
