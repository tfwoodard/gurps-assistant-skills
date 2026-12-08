"""Tests for convert_traits.py's `split_out`: one part of an entry, a labelled paragraph or the
text under a small heading, made an entry of its own of another category (a panel of rules holding
a new disadvantage), and the plan's `entries` `title` for a title the page sets in two sizes. The
chapter is invented.

Run: python -m unittest discover tests
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'gurps-import', 'scripts'))
import convert_traits  # noqa: E402
from test_convert_traits import Page  # noqa: E402
from test_labelled_under import labelled, subheading  # noqa: E402


def chapter():
    p = Page()
    p.line('FEN LORE', size=20.0, heading=2, bold=True)
    p.line('AND THE OWL', size=16.0, heading=3, bold=True)     # one title, set in two sizes
    p.para('Owls know the fen.', 'Some keepers do too.')
    labelled(p, 'Bog Glow', 'Your eyes shine green. -5 points.')
    labelled(p, 'Reed Hush', 'Reeds go still near you. +20%.')
    p.para('It costs more than', 'a plain hush.')
    p.para('In every case, owls', 'take notice.')                # after the parts: the entry's
    subheading(p, 'Flawed Fen Sight')
    p.para('Fen sight fails in fog.', '-10% per kind of fog.')
    p.para('The GM names the fogs.')
    subheading(p, 'Owls at Night')
    p.para('Owls hunt at night.')
    return {'lines': p.lines, 'regions': []}


PLAN = {'source': 'ML', 'chapter': 'ch2', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [], 'sections': [],
        'entries': {'rules/and-the-owl': {'title': 'Fen Lore and the Owl'}},
        'split_out': [
            {'entry': 'rules/and-the-owl', 'label': 'Bog Glow', 'category': 'disadvantages',
             'fields': {'kind': 'disadvantage'}, 'paragraphs': 1,
             'relations': [{'role': 'adds-to', 'to': 'disadvantages/strange-features'}]},
            {'entry': 'rules/and-the-owl', 'label': 'Reed Hush', 'name': 'Reed Hush (Fen Sight)',
             'category': 'modifiers', 'fields': {'kind': 'enhancement'}, 'paragraphs': 2},
            {'entry': 'rules/and-the-owl', 'heading': 'Flawed Fen Sight', 'category': 'modifiers',
             'fields': {'kind': 'limitation'}}]}


def convert(plan=PLAN):
    return convert_traits.convert_chapter(chapter(), json.loads(json.dumps(plan)))


class SplitOutTest(unittest.TestCase):
    def setUp(self):
        entries, self.report = convert()
        self.by = {f'{c}/{e["slug"]}': e for c, e in entries}

    def test_each_part_is_an_entry_of_its_own_category_with_what_follows_it(self):
        self.assertEqual(self.report['errors'], [])
        self.assertEqual(sorted(self.by), ['disadvantages/bog-glow', 'modifiers/flawed-fen-sight',
                                           'modifiers/reed-hush-fen-sight', 'rules/fen-lore-and-the-owl'])
        glow = self.by['disadvantages/bog-glow']
        self.assertEqual([b['text'] for b in glow['content']], ['Your eyes shine green. -5 points.'])
        self.assertEqual((glow['fields'], glow['relations'], glow['section'], glow['page']),
                         ({'kind': 'disadvantage'}, [{'role': 'adds-to', 'to': 'disadvantages/strange-features'}],
                          'Fen Lore and the Owl', 10))
        hush = self.by['modifiers/reed-hush-fen-sight']
        self.assertEqual([b['text'] for b in hush['content']],
                         ['Reeds go still near you. +20%.', 'It costs more than a plain hush.'])
        self.assertEqual(hush['fields'], {'kind': 'enhancement', 'printed_name': 'Reed Hush'})
        self.assertNotIn('relations', hush)
        flawed = self.by['modifiers/flawed-fen-sight']
        self.assertEqual([b['text'] for b in flawed['content']],
                         ['Fen sight fails in fog. -10% per kind of fog.', 'The GM names the fogs.'])

    def test_the_entry_keeps_the_rest_up_to_and_after_them(self):
        lore = self.by['rules/fen-lore-and-the-owl']
        self.assertEqual([b.get('text') for b in lore['content']],
                         ['Owls know the fen. Some keepers do too.', 'In every case, owls take notice.',
                          'Owls at Night', 'Owls hunt at night.'])
        self.assertEqual([s['entry'] for s in self.report['split_out']],
                         ['disadvantages/bog-glow', 'modifiers/reed-hush-fen-sight', 'modifiers/flawed-fen-sight'])

    def test_a_title_in_two_sizes_is_named_whole_with_no_printed_name(self):
        lore = self.by['rules/fen-lore-and-the-owl']
        self.assertEqual(lore['name'], 'Fen Lore and the Owl')
        self.assertNotIn('printed_name', lore['fields'])
        self.assertEqual(self.report['titles'], [{'entry': 'rules/fen-lore-and-the-owl', 'was': 'rules/and-the-owl'}])

    def test_a_label_two_entries_print_takes_the_page_of_its_own_entrys_line(self):
        lines = [{'page': 10, 'text': 'Switchable: You can turn your lamp'},
                 {'page': 11, 'text': 'Switchable'},                        # one word: too few to tell
                 {'page': 11, 'text': 'Switchable: Owls only. You can'},
                 {'page': 12, 'text': 'Switchable: Owls only. You can turn your-'}]
        owner = {'page': 11}
        self.assertEqual(convert_traits.page_of(lines, owner, '*Switchable*: Owls only. You can turn your owl off.'), 11)
        self.assertEqual(convert_traits.page_of(lines, {'page': 12}, '*Switchable*: Owls only. You can turn yours.'), 12)
        self.assertEqual(convert_traits.page_of(lines, owner, '*Hush*: none of these.'), 11)

    def test_a_part_not_found_or_short_of_its_paragraphs_is_an_error(self):
        plan = json.loads(json.dumps(PLAN))
        plan['split_out'][0]['label'] = 'Bog Gleam'
        plan['split_out'][1]['paragraphs'] = 4
        plan['split_out'][2]['entry'] = 'rules/fen-lore'
        _, report = convert(plan)
        self.assertEqual(report['errors'][:3], [
            "plan split_out: rules/and-the-owl has no label 'Bog Gleam'",
            "plan split_out: 'Reed Hush' in rules/and-the-owl has 3 paragraphs before a heading or the end, not 4",
            'plan split_out: rules/fen-lore is no entry of the chapter'])


if __name__ == '__main__':
    unittest.main()
