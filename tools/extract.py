"""Extract every site field that the changed sheets feed.

Usage: python3 -I extract.py <workbook.xlsx> <out.json> [--corr-mode auto|entry]

--corr-mode auto : Rev-28 and earlier: corridor 'used on site' columns G/H/I
                   (automatic) are read.
--corr-mode entry: Rev-28 MEP-aligned: the automatic columns were removed, so
                   the typed entry columns D/E/F are read.
Blank cells are reported in the output under 'blanks' and never treated as done.
"""
import json
import re
import sys

import openpyxl
from openpyxl.utils import get_column_letter as L

ROUND = 4
LEVELS = ['Ground floor', 'Mezzanine', '1st floor', '2nd floor', '3rd floor', '4th floor',
          '5th floor', '6th floor', '7th floor', '8th floor', '9th floor', 'Roof / parapet']


def num(v):
    """Workbook value -> site value. NA stays 'NA' for corridor/elev style,
    numbers are kept; None stays None."""
    if v is None:
        return None
    if isinstance(v, str):
        return v.strip() if v.strip().upper() == 'NA' else None
    return float(v)


def pct_or_none(v):
    """For MEP arrays: NA/blank -> None (renders as empty, excluded from averages)."""
    if isinstance(v, (int, float)):
        return float(v)
    return None


def rnd(v, n=ROUND):
    if v is None or isinstance(v, str):
        return v
    return round(float(v), n)


def stage_map(ws):
    """Column -> stage label from row 2 (merged spans respected)."""
    st = {}
    for rng in ws.merged_cells.ranges:
        if rng.min_row == 2 and rng.max_row == 2:
            v = ws.cell(2, rng.min_col).value
            if v:
                for c in range(rng.min_col, rng.max_col + 1):
                    st[c] = v
    for c in range(1, ws.max_column + 1):
        if c not in st and ws.cell(2, c).value:
            st[c] = ws.cell(2, c).value
    return st


def mep_layout(ws):
    """Walk the MEP Room Tracker header and return item and trade columns."""
    stages = stage_map(ws)
    items, trades = [], []
    sec = None
    for c in range(4, ws.max_column + 1):
        h1 = ws.cell(1, c).value
        h3 = ws.cell(3, c).value
        if h1 and '%' in str(h1):
            trades.append((c, str(h1).strip()))
            sec = None
            continue
        if h1:
            sec = str(h1).strip()
        if h3:
            stage = stages.get(c)
            label = str(h3).strip()
            items.append({'col': c, 'section': sec, 'item': label,
                          'stage': stage, 'label': f"{label} ({stage})" if stage else label})
    return items, trades


def read_mep(ws):
    items, trades = mep_layout(ws)
    rooms, floors = {}, []
    for r in range(4, ws.max_row + 1):
        lab = ws.cell(r, 2).value
        if not lab:
            continue
        lab = str(lab).strip()
        if lab.startswith('Room '):
            key = lab[5:].strip()
            rooms[key] = {
                'items': [pct_or_none(ws.cell(r, it['col']).value) for it in items],
                'trades': [pct_or_none(ws.cell(r, c).value) for c, _ in trades],
                'raw_items': [ws.cell(r, it['col']).value for it in items],
                'ws_row': r,
            }
        elif r <= 10 and ('Floor' in lab or 'ALL' in lab.upper()):
            floors.append({'label': lab,
                           'items': [pct_or_none(ws.cell(r, it['col']).value) for it in items],
                           'trades': [pct_or_none(ws.cell(r, c).value) for c, _ in trades]})
    return items, trades, rooms, floors


def read_corridors(ws, mode):
    out = {}
    cols = {'auto': (7, 8, 9), 'entry': (4, 5, 6)}[mode]
    blanks = []
    cur = None
    for r in range(5, 29):
        floor = ws.cell(r, 1).value
        if floor:
            cur = str(floor).strip().lower()
        side_txt = ws.cell(r, 2).value
        if not side_txt:
            continue
        side = str(side_txt).split('(')[0].strip()
        compass = ws.cell(r, 3).value
        vals = []
        for k, c in zip(('conduit', 'paneling', 'screed'), cols):
            v = ws.cell(r, c).value
            if v is None:
                blanks.append(f"{ws.cell(r, c).coordinate}")
                vals.append(None)
            elif isinstance(v, str) and v.strip().upper() == 'NA':
                vals.append('NA')
            else:
                vals.append(round(float(v), ROUND))
        out.setdefault(cur, []).append({'side': side, 'compass': compass,
                                        'label': 'Corridor / passage',
                                        'conduit': vals[0], 'paneling': vals[1],
                                        'screed': vals[2]})
    return out, blanks


def read_plaster(ws):
    lv, court = [], []
    for r in range(4, 15):
        lab = ws.cell(r, 2).value
        if lab:
            lv.append({'label': str(lab).strip(),
                       'vals': [num(ws.cell(r, c).value) for c in range(3, 7)]})
    for r in range(22, 30):
        lab = ws.cell(r, 2).value
        if lab:
            court.append({'label': str(lab).strip(),
                          'vals': [num(ws.cell(r, c).value) for c in range(3, 7)]})
    return lv, court


def read_gm(ws):
    levels, court = [], []
    for r in range(5, 17):
        levels.append({'label': str(ws.cell(r, 2).value).strip(),
                       'gutka': [rnd(num(ws.cell(r, c).value)) for c in range(3, 7)],
                       'marble': [rnd(num(ws.cell(r, c).value)) for c in range(8, 12)],
                       'avg': rnd(num(ws.cell(r, 13).value))})
    overall = {'label': 'Overall',
               'gutka': [rnd(num(ws.cell(17, c).value)) for c in range(3, 7)],
               'marble': [rnd(num(ws.cell(17, c).value)) for c in range(8, 12)],
               'avg': rnd(num(ws.cell(17, 13).value)),
               'gutka_avg': rnd(num(ws.cell(18, 3).value)),
               'marble_avg': rnd(num(ws.cell(18, 9).value))}
    for r in range(21, 42):
        lab = ws.cell(r, 2).value
        if lab and str(lab).strip() in LEVELS:
            court.append({'label': str(lab).strip(),
                          'vals': [num(ws.cell(r, c).value) for c in range(3, 7)],
                          'avg': rnd(num(ws.cell(r, 13).value)) or 0})
    court_overall = {'label': 'Overall',
                     'vals': [num(ws.cell(42, c).value) for c in range(3, 7)],
                     'avg': rnd(num(ws.cell(42, 13).value))}
    return {'levels': levels, 'overall': overall, 'courtyard': court,
            'courtyard_overall': court_overall}


def room_activities(ws):
    """Room-level heads 0,3,4,5,10-19 from Room Activities (for consistency check)."""
    out = {}
    for r in range(13, ws.max_row + 1):
        lab = ws.cell(r, 2).value
        if lab and str(lab).startswith('Room '):
            out[str(lab)[5:].strip()] = [ws.cell(r, c).value for c in range(4, 24)]
    return out


def build(path, corr_mode):
    wb = openpyxl.load_workbook(path, data_only=True)
    items, trades, rooms, floors = read_mep(wb['MEP Room Tracker'])
    corr, corr_blanks = read_corridors(wb['Corridors'], corr_mode)
    lv, court = read_plaster(wb['External Plaster'])
    gm = read_gm(wb['Gutka & Marble'])

    # blanks in the MEP item and trade cells for guest rooms
    mep_blank = []
    for k, v in rooms.items():
        for it, x in zip(items, v['raw_items']):
            if x is None:
                mep_blank.append(f"{k}:{it['label']}")
    out = {
        'path': path,
        'mep_items': [{'label': i['label'], 'section': i['section'], 'item': i['item'],
                       'stage': i['stage']} for i in items],
        'mep_trades': [t for _, t in trades],
        'mep_rooms': {k: {'items': v['items'], 'trades': v['trades']} for k, v in rooms.items()},
        'mep_floors': floors,
        'corr': corr,
        'corr_blanks': corr_blanks,
        'mep_blanks': mep_blank,
        'plaster': [{'label': x['label'], 'vals': [rnd(y) if not isinstance(y, str) else y for y in x['vals']]} for x in lv],
        'plaster_court': [{'label': x['label'], 'vals': [rnd(y) if not isinstance(y, str) else y for y in x['vals']]} for x in court],
        'gm': gm,
        'room_activities': room_activities(wb['Room Activities']),
        'progress_date': str(wb['Progress Summary']['I2'].value),
    }
    return out


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    mode = 'entry' if '--corr-mode' in sys.argv and sys.argv[sys.argv.index('--corr-mode') + 1] == 'entry' else 'auto'
    data = build(src, mode)
    json.dump(data, open(dst, 'w'), indent=1, default=str)
    print('items', len(data['mep_items']), 'trades', data['mep_trades'], 'rooms', len(data['mep_rooms']))
    print('floors', [f['label'] for f in data['mep_floors']])
    print('corr floors', list(data['corr'].keys()), 'corr blanks', data['corr_blanks'][:10], len(data['corr_blanks']))
    print('mep blanks', len(data['mep_blanks']), data['mep_blanks'][:8])
    print('progress date', data['progress_date'])
