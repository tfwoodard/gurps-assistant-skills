"""Trait lists: a book's summary tables of its traits, one row a trait (the Basic Set's appendix
"Trait Lists": advantages, disadvantages, enhancements, limitations, skills, techniques, spells).

A list is a heading, sometimes a key (lines explaining the columns' marks), and a table under a
header row (`Advantage M/P/Soc X/Sup Cost Page`). The table runs on across halves of a page set
side by side (the plan's `set_gutters` makes each half a column) and across pages, its header row
printed again at the top of each half; a header may have a line above it naming its columns
further ("Time to" over "Cast"). Each word of the header row names a column, and the columns are
parted where the fewest row words cross between one header word and the next column's cells
(header_seps). A row's cell that runs on to a second line (a skill's defaults, a spell's
prerequisites) carries on there, the row's other cells empty; so does a name, set in under
itself (with any other cell run on beside it). A subheading inside a list (MODIFIERS over the
enhancements, then ENHANCEMENTS) stays a heading in the entry.

The plan's `lists` names each one:

    {"heading": "Advantages", "page": 297, "header_starts": "Advantage",
     "name": "Advantages Table", "about": "Every advantage: its types, cost and page",
     "values": {"M/P/Soc": ["M", "P", "Soc", "M/P"]},
     "cells": [{"page": 302, "text": "DX or IQ", "column": "Attr", "why": "..."}]}

`columns` names the header row's columns as printed, where a name takes several words ("Spell
Name", "Time to cast"): the header's words must spell them out in order, and each name is one
column. `page_column` names the column holding each row's page, where it isn't the last (Page
first, a count after the prerequisites). `no_page_column` (true) is for a list that prints no
page at all (a list of counts worked out from another book): no column is checked for pages.
`flush_right` names columns set flush with their header's right edge, where the column before runs
in under that header (a count after long prerequisites): a word is the column's only when it is
the row's last, ends at that edge and stands apart from the word before. `blank` names cells the
page prints empty, {"page", "row" (the row's name), "column", "why"}, each checked against the
page; any other empty cell refuses the list. `split` names words printed run on into the next
cell's ("min.1"), {"page", "word", "into": [two parts], "why"}: each is split where it falls and
said in `words_split`. A `blank` or `split` that matches nothing is an error.
`from_start` (with a `name` and no `heading`) starts a list at the chapter's first line, for a
list whose title the page prints apart, in a frame the plan's `boxes` leaves out.
`values` gives what the list's key says a column holds: any other value is a misread, and refuses
the list. `cells` places words the page prints as one cell though they reach over a neighbouring
column's edge, where no one edge parts the columns for every row; one that matches no row is an
error. A word printed run on into the next cell with no space ("Repair/TL†IQ"), leaving that
cell empty, is split when it ends in a value the column holds in other rows, and the report's
`words_split` says so (check_coverage.py credits it).

A list runs from its heading to the next list's (or the chapter's end). take_lists() makes each a
`tables` entry named `name` (the heading kept as `printed_name`), its key and subheadings as
text, then one table block. Each part of the table (a half, a page) is read on its own columns,
and every part must give the same column names. A part is refused, and the list with it, when its
header names a column no cells fall in, when its cells don't line up (equipment_tables.aligned),
when a row leaves a cell empty (these lists print a mark in every cell), when a row's last cell
isn't a page number (or several), or when a line carries on no row. A refused list is an error
and writes nothing. The header printed again over each part is credited to the word count once
(`folded_keys`).
"""
import re

from entry_text import blocks_from_lines, fix_case, is_table_header, join_lines, mark_paragraphs, plain, slugify, table_data
from equipment_tables import aligned, cells_of

PAGES = re.compile(r'^\d+(?:\s*,\s*\d+)*$')
SET_IN = 3.0          # points: a line whose first word starts this far right of its column's cells carries on


def place_cells(rows, grid, columns, cells_spec, used, placed=None):
    """The plan's `cells`: words the page prints as one cell of a column though they reach over a
    neighbouring column's edge, where no one edge parts the columns for every row (a wide cell
    centred under its header beside another): [{"page", "text", "column", "why"}]. Each cell
    placed goes in `placed`, as (row id, column index)."""
    for r, g in zip(rows, grid):
        for n, c in enumerate(cells_spec):
            if c['page'] != r['page'] or c['column'] not in columns:
                continue
            want = c['text'].split()
            texts = [w[0] for w in r['words']]
            at = next((i for i in range(len(texts) - len(want) + 1) if texts[i:i + len(want)] == want), None)
            if at is None:
                continue
            words = r['words'][at:at + len(want)]
            for col in g:
                col[:] = [w for w in col if not any(w is x for x in words)]
            g[columns.index(c['column'])] += words
            g[columns.index(c['column'])].sort(key=lambda w: w[1])
            used.add(n)
            if placed is not None:
                placed.add((id(r), columns.index(c['column'])))


def split_run_on(grid, columns, report, where):
    """A word that runs on into the next column's value, printed with no space ("Repair/TL†IQ"):
    when a row's cell is empty and the cell before it ends in a word ending with a value the
    column prints in other rows, that value is split off into it (said in the report)."""
    for k in range(1, len(columns)):
        values = sorted({' '.join(w[0] for w in g[k]) for g in grid if len(g[k]) == 1}, key=len, reverse=True)
        for g in grid:
            if g[k] or not g[k - 1]:
                continue
            w = g[k - 1][-1]
            v = next((v for v in values if len(w[0]) > len(v) and w[0].endswith(v)), None)
            if v:
                cut = w[1] + (w[2] - w[1]) * (len(w[0]) - len(v)) / len(w[0])
                g[k - 1][-1] = [w[0][:-len(v)], w[1], cut]
                g[k].append([v, cut, w[2]])
                report.setdefault('words_split', []).append({'entry': where, 'word': w[0], 'into': [w[0][:-len(v)], v],
                                                             'why': f'no space before a value of column {columns[k]!r}'})


def is_header(l, first_word):
    # (set as a heading, or in bold italics at the text's size, as a text table's header is)
    return bool(l.get('heading') or is_table_header(l)) and bool(l.get('words')) and l['words'][0][0] == first_word


def header_over(l, header):
    """A heading line just above a header row, inside its span and clear of its first column: more
    of its columns' names ("Time to" over "Cast"). A key line above the header starts at the
    margin, over the first column, and is not one."""
    words = header.get('words') or []
    return bool(l.get('heading')) and l['page'] == header['page'] and l.get('column') == header.get('column') and \
        0 < header['top'] - l['top'] <= 1.6 * header['size'] and len(words) > 1 and \
        l['x0'] >= words[1][1] - 1 and l['x1'] <= header['x1'] + 1


def header_seps(header, rows):
    """Column separators, one between each two words of the header row (each names a column): the
    place between the first word's middle and the next column's cells (the next word's middle, or
    the first row word starting under it, if sooner) that the fewest row words cross, the middle
    of the widest such stretch (a cell may reach left of its header word: "-1 or -5 to -15"
    under "Cost").
    A word that crosses it goes by its middle."""
    seps = []
    words = [w for r in rows for w in r['words']]
    for a, b in zip(header['words'], header['words'][1:]):
        # up to the next header word's middle, or the first word that starts at or after its start
        # (a cell of that column, set left under it or centred under a wider header), if sooner
        mid = (b[1] + b[2]) / 2
        lo, hi = (a[1] + a[2]) / 2, min([mid] + [w[1] for w in words if b[1] - 1 <= w[1] <= mid])
        xs = [lo + 0.5 * k for k in range(int((hi - lo) / 0.5) + 1)]
        if not xs:
            seps.append((a[2] + b[1]) / 2)
            continue
        cross = [sum(1 for w in words if w[1] < x < w[2]) for x in xs]
        least = min(cross)
        best, run = (0, 0), None
        for k, c in enumerate(cross + [least + 1]):
            if c == least and run is None:
                run = k
            elif c != least and run is not None:
                if k - run > best[1] - best[0]:
                    best = (run, k)
                run = None
        seps.append((xs[best[0]] + xs[best[1] - 1]) / 2)
    return seps


def slash_joined(parts):
    """A cell's lines, those after a line ending in a slash joined to it with no space."""
    out = []
    for p in parts:
        if out and out[-1].endswith('/'):
            out[-1] += p
        else:
            out.append(p)
    return out


def named_header(header, names):
    """The header row with its words grouped into the plan's `columns` (names of several words,
    "Time to cast", each one column), or (None, failure) when its words don't spell them out."""
    words, merged, i = header.get('words') or [], [], 0
    for name in names:
        n = len(name.split())
        got = ' '.join(w[0] for w in words[i:i + n])
        if got != name:
            return None, f'p{header["page"]}: the header {header["text"]!r} does not name the plan\'s column {name!r} ' \
                         f'next (it has {got!r})'
        merged.append([name, words[i][1], words[i + n - 1][2]])
        i += n
    if i < len(words):
        return None, f'p{header["page"]}: the header {header["text"]!r} goes on past the plan\'s columns: ' + \
                     ' '.join(w[0] for w in words[i:])
    return dict(header, words=merged), None


def split_glued(rows, spec, report, where, used):
    """The plan's `split`: a word the page prints run on into the next cell's, no space between
    ("min.1": one cell ends "min.", the next starts "1"), split into its parts where it falls:
    [{"page", "word", "into": [first, second], "why"}]. Each split is in the report's
    `words_split`. Returns the ids of the second parts: each starts a cell, whatever the gap."""
    starts = set()
    for n, s in enumerate(spec.get('split', [])):
        if ''.join(s['into']) != s['word']:
            continue
        for r in rows:
            if r['page'] != s['page']:
                continue
            for i, w in enumerate(r['words']):
                if w[0] != s['word']:
                    continue
                cut = w[1] + (w[2] - w[1]) * len(s['into'][0]) / len(w[0])
                second = [s['into'][1], cut, w[2]]
                r['words'][i:i + 1] = [[s['into'][0], w[1], cut], second]
                starts.add(id(second))
                report.setdefault('words_split', []).append({'entry': where, 'word': s['word'], 'into': s['into'],
                                                             'why': s.get('why', 'the plan splits it')})
                used.add(n)
                break
    return starts


def flush_right(header, rows, grid, columns, names, starts=frozenset()):
    """The plan's `flush_right`: columns whose cells are set flush with their header's right edge (a
    count under a wide header the cells before it run in under). A word there is the column's when
    it is the row's last and ends at that edge, and either stands further than a word space from
    the word before it (or was split from it by the plan: `starts`) or is a value the column holds
    in rows where it does (a count set close after long prerequisites); any other goes back to the
    column before."""
    for name in names:
        if name not in columns or columns.index(name) == 0 or len(header['words']) != len(columns):
            continue
        k = columns.index(name)
        edge = header['words'][k][2]

        def placed(r, w):
            at = next((i for i, x in enumerate(r['words']) if x is w), None)
            before = r['words'][at - 1] if at else None
            flush = at == len(r['words']) - 1 and abs(w[2] - edge) <= 2.0
            return flush, flush and (before is None or id(w) in starts or w[1] - before[2] > 0.4 * r.get('size', 8.0))

        clear = {w[0] for r, g in zip(rows, grid) for w in g[k] if placed(r, w)[1]}
        for r, g in zip(rows, grid):
            keep = []
            for w in g[k]:
                flush, apart = placed(r, w)
                (keep if apart or (flush and w[0] in clear) else g[k - 1]).append(w)
            g[k] = keep
            g[k - 1].sort(key=lambda x: x[1])


def read_part(header, over, rows, report, where, vocab, spec=None, used=None):
    """One part of a list (a half or a page) -> (columns, rows of cells, failures). The list's plan
    may give its `columns` (header names of several words), `page_column` (the column holding each
    row's page; the last, if not given) or `no_page_column`, `flush_right`, `blank`, `split` and
    `cells`."""
    failures = []
    spec = spec or {}
    used = {'cells': set(), 'blank': set(), 'split': set()} if used is None else used
    page_column = spec.get('page_column')
    if not rows:
        return [], [], [f'p{header["page"]} {header.get("column")}: a header with no rows under it']
    rows = [dict(r, words=[list(w) for w in r['words']]) for r in rows]     # (the layout's lines stay as read)
    starts = split_glued(rows, spec, report, where, used['split'])
    if spec.get('columns'):
        header, failure = named_header(header, spec['columns'])
        if failure:
            return [], [], [failure]
    seps = header_seps(header, rows)
    names = cells_of(header, seps)
    tops = cells_of(over, seps) if over else [[] for _ in names]
    columns = [' '.join(w[0] for w in t + n) for t, n in zip(tops, names)]
    if any(not n for n in names):
        failures.append(f'p{header["page"]}: a column with no name in the header {header["text"]!r} ({columns})')
    grid = [cells_of(r, seps) for r in rows]
    flush_right(header, rows, grid, columns, spec.get('flush_right', []), starts)
    placed = set()
    place_cells(rows, grid, columns, spec.get('cells', []), used['cells'], placed)
    split_run_on(grid, columns, report, where)
    # A cell's words are a word space apart: a wider gap inside one is a word of the next or last
    # column taken into it (a wide cell centred under its header), unless the plan placed it.
    for r, g in zip(rows, grid):
        for k, ws in enumerate(g):
            wide = [(a[0], b[0]) for a, b in zip(ws, ws[1:]) if b[1] - a[2] > 0.5 * r.get('size', 8.0)]
            if wide and (id(r), k) not in placed:
                failures.append(f'p{r["page"]}: column {columns[k]!r} holds {" ".join(w[0] for w in ws)!r}, with a gap '
                                f'wider than a word space after {wide[0][0]!r}: a word of the next cell? (the '
                                f'plan\'s `cells` places a wide cell)')
    first_left = min(r['words'][0][1] for r, g in zip(rows, grid) if g[0])
    out, parts, firsts = [], [], []
    for r, g in zip(rows, grid):
        # a line set in carries on the row above: its name, and any other cell run on with it
        carries = not g[0] or r['words'][0][1] > first_left + SET_IN
        if carries:
            if not out:
                failures.append(f'p{r["page"]}: {r["text"][:40]!r} carries on no row')
                continue
            for k, ws in enumerate(g):
                if ws:
                    parts[-1][k].append(' '.join(w[0] for w in ws))
            continue
        firsts.append(g)
        parts.append([[' '.join(w[0] for w in ws)] if ws else [] for ws in g])
        out.append(None)
    # a cell carried on to the next line after a slash ("Oil/" over "Wax") joins it with no space
    cells = [[join_lines(slash_joined(p), report, where, vocab) if p else '' for p in row] for row in parts]
    for k in range(len(seps) + 1):
        col = [g[k] for g in firsts if g[k]]
        off = aligned(col) if len(col) >= 3 else []
        if off:
            failures.append(f'p{header["page"]}: column {columns[k]!r} has cells that line up with no others: ' +
                            ', '.join(repr(' '.join(w[0] for w in col[i])) for i in off[:3]))
    if page_column is not None and page_column not in columns:
        return columns, cells, failures + [f'p{header["page"]}: plan page_column {page_column!r} is not one of {columns}']
    pk = columns.index(page_column) if page_column is not None else len(columns) - 1
    blank = spec.get('blank', [])
    for row in cells:
        label = row[1] if pk == 0 and len(row) > 1 else row[0]
        for k, c in enumerate(row):
            if c:
                continue
            n = next((n for n, b in enumerate(blank) if b['page'] == header['page'] and b['row'] == label and
                      b['column'] == columns[k]), None)
            if n is not None:
                used['blank'].add(n)
                report.setdefault('blank_cells', []).append({'entry': where, 'page': header['page'], 'row': label,
                                                             'column': columns[k], 'why': blank[n].get('why', '')})
        if any(not c and not any(b['page'] == header['page'] and b['row'] == label and b['column'] == columns[k]
                                 for b in blank) for k, c in enumerate(row)):
            failures.append(f'p{header["page"]}: the row {label!r} has an empty cell (every cell prints a mark, but '
                            f'those the plan\'s `blank` names): {dict(zip(columns, row))}')
        if not spec.get('no_page_column') and not PAGES.match(row[pk]):
            failures.append(f'p{header["page"]}: the row {label!r} ' +
                            (f'ends {row[pk]!r}' if pk == len(columns) - 1 else f'has {row[pk]!r} under {columns[pk]!r}') +
                            ', not a page')
    return columns, cells, failures


def read_list(spec, lines, report, vocab, where):
    """A list's lines (its heading first) -> (text lines before the table, columns, cells, parts,
    failures)."""
    first = spec.get('header_starts', '')
    before, parts, current = [], [], None
    body = lines[1:]
    for i, l in enumerate(body):
        if is_header(l, first):
            over = next((p for p in reversed(body[max(0, i - 2):i]) if header_over(p, l)), None)
            if over is not None:
                if current is not None and current['rows'] and current['rows'][-1] is over:
                    current['rows'].pop()
                elif over in before:
                    before.remove(over)
            current = {'header': l, 'over': over, 'rows': []}
            parts.append(current)
        elif current is None:
            before.append(l)
        elif l.get('heading') and l['size'] > current['header']['size'] + 1 and \
                not header_over(l, next((x for x in body[i + 1:i + 3] if is_header(x, first)), {'page': None})):
            before.append(l)     # a subheading between parts is text of the list (it is never inside one)
        else:
            current['rows'].append(l)
    failures, columns, cells, used = [], None, [], {'cells': set(), 'blank': set(), 'split': set()}
    if not parts:
        return before, [], [], [], [f'no header row starting {first!r}']
    for part in parts:
        cols, rows, fails = read_part(part['header'], part['over'], part['rows'], report, where, vocab, spec, used)
        failures += fails
        if columns is None:
            columns = cols
        elif cols and cols != columns:
            failures.append(f'p{part["header"]["page"]}: the columns {cols} are not the first part\'s {columns}')
        cells += rows
    # the values the list's key gives a column (Diff: E, A, H, VH): any other is a misread
    for col, allowed in spec.get('values', {}).items():
        if col not in (columns or []):
            failures.append(f'plan values: no column {col!r} in {columns}')
            continue
        k = columns.index(col)
        odd = [r for r in cells if r[k] not in allowed]
        if odd:
            failures.append(f'column {col!r} holds values the plan does not give it: ' +
                            ', '.join(f'{r[0]!r}: {r[k]!r}' for r in odd[:5]))
    for n, c in enumerate(spec.get('cells', [])):
        if n not in used['cells']:
            failures.append(f'plan cells: {c["text"]!r} on p{c["page"]} is in no row of the list')
    for n, b in enumerate(spec.get('blank', [])):
        if n not in used['blank']:
            failures.append(f'plan blank: {b["row"]!r} on p{b["page"]} has no empty {b["column"]!r} cell')
    for n, s in enumerate(spec.get('split', [])):
        if n not in used['split']:
            failures.append(f'plan split: {s["word"]!r} on p{s["page"]} is in no row of the list, or isn\'t '
                            f'{"+".join(s.get("into", []))!r}')
    for name in spec.get('flush_right', []):
        if columns and name not in columns:
            failures.append(f'plan flush_right: no column {name!r} in {columns}')
    return before, columns or [], cells, parts, failures


def take_lists(lines, plan, report, vocab, source, chapter):
    """Take the plan's trait lists out of `lines`. Returns (the other lines, entries as
    (category, entry))."""
    specs = plan.get('lists', [])
    starts = []
    for spec in specs:
        if spec.get('from_start'):
            # a list whose title the page prints apart (in a frame the plan leaves out): it starts
            # at the chapter's first line, under a heading of its own name
            i = 0 if lines else None
            if spec.get('heading') or not spec.get('name') or (lines and lines[0]['page'] != spec['page']):
                report['errors'].append(f'plan list {spec.get("name")!r}: a list `from_start` takes a `name`, no '
                                        f'`heading`, and the `page` the chapter starts on')
                i = None
        else:
            i = next((k for k, l in enumerate(lines) if l['page'] == spec['page'] and l.get('heading') and
                      fix_case(plain(l['text']).strip()).lower() == spec['heading'].lower()), None)
            if i is None:
                report['errors'].append(f'plan list {spec["heading"]!r}: no such heading on p{spec["page"]}')
        starts.append(i)
    found = sorted((i, s) for i, s in zip(starts, specs) if i is not None)
    taken, entries = set(), []
    for n, (i, spec) in enumerate(found):
        end = found[n + 1][0] if n + 1 < len(found) else len(lines)
        # (a frame the plan's `boxes` leaves out, the title's, is left for it to leave out)
        own = [l for l in lines[i:end] if not l.get('furniture') and not l.get('aside') and
               not plan.get('boxes', {}).get(l.get('box') or '', {}).get('leave_out')]
        taken |= {id(l) for l in own}
        if spec.get('from_start'):
            own = [{'page': spec['page'], 'text': spec['name'], 'heading': 2}] + own
        name = spec.get('name') or fix_case(plain(own[0]['text']).strip())
        where = f'tables/{slugify(name)}'
        before, columns, cells, parts, failures = read_list(spec, own, report, vocab, where)
        # A list's key is set larger than its rows, which are most of the pages, so the layout takes
        # its size for a heading's; a key line not wholly bold is text (a subheading in a list, its
        # Notes heading, is bold).
        before = [dict(l, heading=None) if l.get('heading') and not all(s['bold'] for s in l['spans']) else l
                  for l in before]
        if plan.get('indent', True):
            # the key's paragraphs, as the chapter's text is marked (after the lists are taken out)
            mark_paragraphs(before, set(plan.get('run_on_labels', [])))
        note = {'entry': where, 'page': spec['page'], 'columns': columns, 'rows': len(cells), 'parts': len(parts),
                'failures': failures}
        report.setdefault('lists', []).append(note)
        if failures:
            report['errors'].append(f'{where} (p{spec["page"]}): the list was not read: ' + '; '.join(failures[:5]) +
                                    (f' (and {len(failures) - 5} more)' if len(failures) > 5 else ''))
            continue
        # the header printed again over each part: its words are the columns' names, kept once
        if len(parts) > 1:
            report.setdefault('folded_keys', []).append(
                {'region': ' / '.join(p['header']['text'] for p in parts[1:]), 'entry': where,
                 'cells': [w[0] for p in parts[1:] for w in (p['over']['words'] if p['over'] else []) + p['header']['words']]})
        block = {'type': 'table', 'title': '', 'columns': columns, 'rows': cells,
                 'data': table_data(columns, cells, report, where)}
        fields = {'printed_name': fix_case(plain(own[0]['text']).strip())} if name != fix_case(plain(own[0]['text']).strip()) else {}
        fields.update(spec.get('fields', {}))
        if spec.get('about'):
            fields['about'] = spec['about']
        entries.append(('tables', {
            'slug': slugify(name), 'name': name, 'source': source, 'chapter': chapter,
            'section': fix_case(plain(own[0]['text']).strip()), 'page': own[0]['page'], 'fields': fields,
            'level': own[0].get('heading', 2),
            'content': blocks_from_lines(before, report, where, vocab) + [block]}))
    return [l for l in lines if id(l) not in taken], entries
