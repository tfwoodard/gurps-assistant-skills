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


def knacks():
    """A list of knacks that print no cost (each costs a point): one alone, then a name over
    knacks set smaller, each a name alone over its text, then another at the list's own size."""
    p = Page()
    p.line('KNACKS', size=20.0, heading=2, bold=True)
    p.para('Each knack costs 1 point.')
    p.name('Net Knack')
    p.para('You mend nets by feel.')
    p.name('Boat Knacks')
    p.para('Knacks for a boat crew.')
    p.line('Oar Rhythm', size=11.0, heading=4, bold=True)
    p.para('You row all night.')
    p.line('Sail Feel*', size=11.0, heading=4, bold=True)
    p.para('You sense the wind turn.')
    p.name('Shell Ear')
    p.para('You hear the tide in a shell.')
    return {'lines': p.lines, 'regions': []}


class KnackGroupTest(unittest.TestCase):
    def test_in_a_list_with_no_cost_lines_a_name_alone_at_the_smaller_size_is_a_groups_trait(self):
        plan = {'source': 'ML', 'chapter': 'ch1', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
                'sections': [{'heading': 'Knacks', 'page': 10,
                              'traits': {'category': 'advantages', 'kind': 'perk', 'no_cost_line': True,
                                         'marks': {'*': 'odd'}, 'members': {'name_size': 11.0},
                                         'fields': {'cost': '1 point', 'leveled': False}}}]}
        entries, report = convert_traits.convert_chapter(knacks(), plan)
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(report['errors'], [])
        self.assertEqual(sorted(by), ['advantages/boat-knacks', 'advantages/net-knack', 'advantages/oar-rhythm',
                                      'advantages/sail-feel', 'advantages/shell-ear', 'rules/knacks'])
        self.assertEqual(by['advantages/boat-knacks']['fields'], {'kind': 'perk', 'odd': False, 'group': True})
        oar = by['advantages/oar-rhythm']
        self.assertEqual((oar['section'], oar['fields']['cost'], oar['relations']),
                         ('Boat Knacks', '1 point', [{'role': 'adds-to', 'to': 'advantages/boat-knacks'}]))
        self.assertEqual(oar['content'][0]['text'], 'You row all night.')
        self.assertTrue(by['advantages/sail-feel']['fields']['odd'])
        shell = by['advantages/shell-ear']
        self.assertEqual((shell['section'], shell.get('relations')), ('Knacks', None))
        self.assertEqual(report['trait_groups'], [{'group': 'advantages/boat-knacks', 'page': 10,
                                                   'members': ['Oar Rhythm', 'Sail Feel']}])


def styles():
    """A list of fighting styles named at 20 points, each over its points at 11: one alone (in
    capitals); a family with no points over its styles named at 14, each over its points at 11 (the
    first of the family's name); then two panels of styles named at 14: one under a title at 18,
    one with no title."""
    p = Page()
    p.line('STYLES', size=36.0, heading=1, bold=True)
    p.para('Every style, in order.')
    p.line('OAR DANCE', size=20.0, heading=2, bold=True)
    p.cost('2 points')
    p.para('Fighting with an oar.')
    p.line('NET FIGHTING', size=20.0, heading=2, bold=True)
    p.para('Styles of the net.')
    p.line('Net Fighting', size=14.0, heading=3, bold=True)
    p.cost('3 points')
    p.para('The net alone.')
    p.line('Harbor Net', size=14.0, heading=3, bold=True)
    p.cost('2 points')
    p.para('The net and a hook.')
    p.at(box='10.1', y=500.0)
    p.line('Boat Styles', size=18.0, heading=2, bold=True)
    p.line('Skiff Rowing', size=14.0, heading=3, bold=True)
    p.cost('1 point')
    p.para('Rowing as a fight.')
    p.at(box='10.2', y=600.0)
    p.line('Raft Poling', size=14.0, heading=3, bold=True)
    p.cost('2 points')
    p.para('A pole on a raft.')
    return {'lines': p.lines, 'regions': [{'id': '10.1', 'kind': 'box', 'page': 10, 'bbox': [50, 480, 400, 560]},
                                          {'id': '10.2', 'kind': 'box', 'page': 10, 'bbox': [50, 580, 400, 660]}]}


class StyleListTest(unittest.TestCase):
    def test_families_with_points_under_their_styles_panels_of_styles_and_a_rename_by_size(self):
        plan = {'source': 'ML', 'chapter': 'ch5', 'name_size': 20.0, 'cost_size': 11.0, 'icons': [],
                'sections': [{'heading': 'Styles', 'page': 10,
                              'traits': {'category': 'templates', 'kind': 'style', 'line': 'points',
                                         'name_size': 20.0, 'members': {'name_size': 14.0}}}],
                'rename': [{'page': 10, 'name': 'Net Fighting', 'section': 'Styles', 'size': 20.0,
                            'to': 'Net Fighting Styles'}],
                'boxes': {'10.1': {'traits': {'from': 'Styles', 'name_size': 14.0}},
                          '10.2': {'traits': {'from': 'Styles', 'name_size': 14.0, 'name': 'Raft Poling'}}}}
        entries, report = convert_traits.convert_chapter(styles(), plan)
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(report['errors'], [])
        self.assertEqual(sorted(by), ['rules/styles', 'templates/harbor-net', 'templates/net-fighting',
                                      'templates/net-fighting-styles', 'templates/oar-dance', 'templates/raft-poling',
                                      'templates/skiff-rowing'])
        self.assertEqual(by['templates/oar-dance']['name'], 'Oar Dance')
        self.assertEqual(by['templates/oar-dance']['fields'], {'kind': 'style', 'points': '2 points'})
        family = by['templates/net-fighting-styles']
        self.assertEqual((family['name'], family['fields']['group'], family['fields']['printed_name']),
                         ('Net Fighting Styles', True, 'Net Fighting'))
        net = by['templates/net-fighting']
        self.assertEqual((net['fields'], net['relations']),
                         ({'kind': 'style', 'points': '3 points'},
                          [{'role': 'adds-to', 'to': 'templates/net-fighting-styles'}]))
        skiff = by['templates/skiff-rowing']
        self.assertEqual((skiff['section'], skiff['fields'], skiff['content'][0]['text']),
                         ('Boat Styles', {'kind': 'style', 'points': '1 point'}, 'Rowing as a fight.'))
        raft = by['templates/raft-poling']
        self.assertEqual((raft['section'], raft['fields']['points']), ('Raft Poling', '2 points'))
        self.assertEqual(report['boxes_as_lists'], [{'box': '10.1', 'list': 'Styles', 'section': 'Boat Styles'},
                                                    {'box': '10.2', 'list': 'Styles', 'section': 'Raft Poling'}])
        # the panels' titles: one left out with nothing of its own under it; the name given to the
        # other is no printed heading, and is not listed
        self.assertEqual([x['text'] for x in report['left_out']], ['Boat Styles'])


class IntroTraitsTest(unittest.TestCase):
    def test_an_opening_that_runs_on_into_traits_is_a_section_and_its_traits_the_list(self):
        p = Page()
        p.para('Mud spells shape the marsh', 'floor.')                   # the opening, its title in a frame
        p.name('Firm Mud')
        p.cost('Regular')
        p.para('Makes mud hold a step.')
        p.line('MUD SPIRITS', size=20.0, heading=2, bold=True)
        p.para('Spirits of the mud answer.')
        plan = {'source': 'ML', 'chapter': 'ch7', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
                'intro': {'name': 'Mud Spells', 'traits': {'category': 'spells', 'kind': 'spell', 'line': 'spell',
                                                          'fields': {'college': 'Mud'}}}}
        entries, report = convert_traits.convert_chapter({'lines': p.lines, 'regions': []}, plan)
        self.assertEqual(report['errors'], [])
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(sorted(by), ['rules/mud-spells', 'rules/mud-spirits', 'spells/firm-mud'])
        self.assertEqual(by['rules/mud-spells']['content'][0]['text'], 'Mud spells shape the marsh floor.')
        self.assertEqual((by['spells/firm-mud']['section'], by['spells/firm-mud']['fields']['college'],
                          by['spells/firm-mud']['fields']['class']), ('Mud Spells', 'Mud', 'Regular'))
        # without `traits`, the opening and the spell in it are one rules entry, as before
        plan['intro'].pop('traits')
        entries, report = convert_traits.convert_chapter({'lines': p.lines, 'regions': []}, plan)
        self.assertEqual(sorted(f'{c}/{e["slug"]}' for c, e in entries), ['rules/mud-spells', 'rules/mud-spirits'])


class SpellListTest(unittest.TestCase):
    def test_spell_lines_pointers_a_spell_on_a_panel_and_blank_cells(self):
        p = Page()
        p.line('MUD SPELLS', size=20.0, heading=2, bold=True)
        p.para('Spells of the marsh floor.')
        p.name('Firm Mud')
        p.cost('Regular or Blocking')                       # either of two classes
        p.para('Makes mud hold a step.')
        p.name('Sink')
        p.cost('Regular; Special Resistance')               # a resistance of its own kind
        p.para('The subject sinks to the knee.')
        p.line('Depth Turns', size=9.5, bold=True, italic=True,
               spans=[{'text': 'Depth Turns', 'size': 9.5, 'bold': True, 'italic': True}])
        p.line('Knee           1')
        p.line('Waist          3', indent=0.0)
        p.line('Neck', indent=0.0)
        p.name('Mud Sight')                                 # written up in another college
        p.para('As listed under Earth Spells, p. 50.')
        p.at(box='10.1', y=500.0)                            # a spell on a panel of its own
        p.name('Bog Light')
        p.cost('Regular; Automatic Resistance')
        p.para('A light that leads astray.')
        doc = {'lines': p.lines, 'regions': [{'id': '10.1', 'kind': 'table', 'page': 10, 'bbox': [50, 480, 400, 560]}]}
        for l in doc['lines']:
            if l['text'] in ('Knee           1', 'Waist          3', 'Neck'):
                l['words'] = [[w, 66 + 100 * k, 66 + 100 * k + 20] for k, w in enumerate(l['text'].split())]
                l['x0'], l['x1'] = 66, l['words'][-1][2]
            if l['text'] == 'Depth Turns':
                l['words'] = [['Depth', 66, 86], ['Turns', 166, 186]]
                l['x0'], l['x1'] = 66, 186
        traits = {'category': 'spells', 'kind': 'spell', 'line': 'spell', 'pointers': True}
        plan = {'source': 'ML', 'chapter': 'ch7', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
                'sections': [{'heading': 'Mud Spells', 'page': 10, 'traits': traits}],
                'boxes': {'10.1': {'in_text': True}}, 'blank_cells': {'spells/sink': [[3, 2]]}}
        entries, report = convert_traits.convert_chapter(json.loads(json.dumps(doc)), plan)
        self.assertEqual(report['errors'], [])
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(by['spells/firm-mud']['fields']['class'], 'Regular or Blocking')
        self.assertEqual((by['spells/sink']['fields']['class'], by['spells/sink']['fields']['resisted']),
                         ('Regular', 'Special Resistance'))
        self.assertEqual(by['spells/bog-light']['fields']['resisted'], 'Automatic Resistance')
        self.assertEqual(by['spells/mud-sight']['fields']['see'], 'As listed under Earth Spells, p. 50.')
        self.assertEqual(report['boxes_in_text'], [{'box': '10.1', 'lines': 3}])
        table = next(b for b in by['spells/sink']['content'] if b['type'] == 'table')
        self.assertEqual(table['rows'], [['Knee', '1'], ['Waist', '3'], ['Neck', '']])
        plan.pop('blank_cells')
        _, report = convert_traits.convert_chapter(json.loads(json.dumps(doc)), plan)
        self.assertTrue(any('row 3 has nothing in column 2' in e for e in report['errors']))


class SpellLineTest(unittest.TestCase):
    def test_classes_by_comma_or_or_and_a_resistance_with_more_after_it(self):
        m = convert_traits.SPELL_LINE.match('Regular, Area; Special Resistance; Resists Lamp spells')
        self.assertEqual((m.group('spell_class'), m.group('resisted')),
                         ('Regular, Area', 'Special Resistance; Resists Lamp spells'))
        self.assertIsNone(convert_traits.SPELL_LINE.match('Regular; Lamp-lit only'))


class BoxIntoAndPagedNamesTest(unittest.TestCase):
    def test_a_frame_into_a_section_and_two_sections_of_one_name_named_apart(self):
        p = Page()
        p.line('WICK RUNES', size=20.0, heading=2, bold=True)
        p.para('The wick runes are an old script.')
        p.line('READING THE WICK', size=20.0, heading=2, bold=True)
        p.para('Hold it to the light.')
        p.at(page=11, y=80.0)
        p.line('LAMP RUNES', size=20.0, heading=2, bold=True)
        p.para('Lamp runes are newer.')
        p.line('READING THE WICK', size=20.0, heading=2, bold=True)
        p.para('Hold it to the dark.')
        p.at(page=10, box='10.1', y=500.0)
        p.line('Wick Runes', size=14.0, heading=3, bold=True)            # a frame titled as the section
        p.para('Each rune drawn with its meaning.')
        doc = {'lines': p.lines, 'regions': [{'id': '10.1', 'kind': 'box', 'page': 10, 'bbox': [50, 480, 400, 560]}]}
        plan = {'source': 'ML', 'chapter': 'ch9', 'name_size': 14.0, 'cost_size': 11.0, 'icons': [],
                'boxes': {'10.1': {'into': 'rules/wick-runes'}},
                'entries': {'rules/reading-the-wick@10': {'name': 'Reading the Wick (Wick Runes)'}}}
        entries, report = convert_traits.convert_chapter(json.loads(json.dumps(doc)), plan)
        # the paged key names the first, on p10; the second, on p11, keeps its name
        by = {f'{c}/{e["slug"]}': e for c, e in entries}
        self.assertEqual(report['errors'], [])
        self.assertIn('rules/reading-the-wick-wick-runes', by)
        self.assertEqual(by['rules/reading-the-wick-wick-runes']['fields']['printed_name'], 'Reading the Wick')
        self.assertIn('rules/reading-the-wick', by)
        self.assertEqual([b.get('text') for b in by['rules/wick-runes']['content']],
                         ['The wick runes are an old script.', 'Wick Runes', 'Each rune drawn with its meaning.'])
        self.assertEqual(report['boxes_into'], [{'box': '10.1', 'into': 'rules/wick-runes'}])


if __name__ == '__main__':
    unittest.main()
