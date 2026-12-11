import json, re, sys, copy, datetime
NOW = sys.argv[1]  # ISO timestamp with +05:00
DATE = '2026-12-11'
dec = json.JSONDecoder()
new = json.load(open('ex_new.json'))
live_html = open('live.html', encoding='utf8').read()
pub_html = open('public_orig.html', encoding='utf8').read()

def get(h, n):
    m = re.search(r'const ' + n + r' = ', h)
    return dec.raw_decode(h, m.end())[0]

def put(h, n, obj):
    m = re.search(r'const ' + n + r' = ', h)
    _, end = dec.raw_decode(h, m.end())
    assert h[end] == ';', (n, h[end:end+5])
    js = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    return h[:m.end()] + js + h[end:]

def stage_no(s):
    m = re.search(r'(\d)', s or '')
    return m.group(1) if m else None

# ---- MEP structure (grid) ----
cols, idx_item = [], []
for i, it in enumerate(new['mep_items']):
    cols.append({'section': it['section'], 'item': it['item'], 'col': len(cols), 'key': None,
                 'stage': stage_no(it['stage']), 'kind': 'item'})
trade_names = new['mep_trades']
for t in trade_names:
    kind = 'overall' if 'overall' in t.lower() else 'trade'
    cols.append({'section': 'TRADE TOTAL  (average of items)', 'item': t, 'col': len(cols),
                 'key': None, 'stage': None, 'kind': kind})
rows = []
for f in new['mep_floors']:
    vals = f['items'] + f['trades']
    rows.append({'label': f['label'], 'vals': vals})
# keep only the first 7 blocks: floors 3..8 and ALL
rows = rows[:7]
rows[-1]['label'] = 'ALL GUEST ROOMS'
MEP = {'cols': cols, 'rows': rows}
MEP_ROOM_ITEMS = [it['label'] for it in new['mep_items']]
MEP_ROOM_SECTIONS = [it['section'] for it in new['mep_items']]
MEP_ROOM_RAW = {k: v['items'] for k, v in new['mep_rooms'].items()}

# ---- ELEV / GM ----
ELEV_PLASTER = new['plaster']
ELEV_COURT = new['plaster_court']
gm_live = get(live_html, 'GM')
GM = {'levels': new['gm']['levels'], 'courtyard': new['gm']['courtyard'],
      'notes': gm_live['notes'], 'overall': new['gm']['overall'],
      'courtyard_overall': new['gm']['courtyard_overall']}

# ---- DATA ----
data_live = get(live_html, 'DATA')
DATA = copy.deepcopy(data_live)
DATA['asof'] = {'date': DATE, 'updated': NOW}
for r in DATA['rooms']:
    mv = new['mep_rooms'][r['room']]['trades'][:4]
    for k, v in enumerate(mv):
        r['vals'][6 + k] = v
# ---- daily record ----
P_live = get(live_html, 'PROGRESS_DAYS')
prev = P_live['2026-12-01']
elev = {
    'gutka': {x['label']: x['gutka'] for x in GM['levels']},
    'marble': {x['label']: x['marble'] for x in GM['levels']},
    'plaster': {x['label']: x['vals'] for x in ELEV_PLASTER},
    'court_plaster': {x['label']: x['vals'] for x in ELEV_COURT},
    'court_gutka': {x['label']: x['vals'] for x in GM['courtyard']},
}
for k in ('stair1', 'stair2', 'stair3', 'stair4', 'stair5'):
    elev[k] = prev['elev'][k]
rowsrec = {r['room']: r['vals'] for r in DATA['rooms']}
rec_priv = {'note': 'Workbook 11 Dec (Rev-28 MEP-aligned)', 'updated': NOW, 'publishedAt': NOW,
            'rows': rowsrec, 'elev': elev, 'mep': MEP_ROOM_RAW,
            'corr': new['corr']}
def head_avg(rows):
    out = []
    for i in range(20):
        v = [r[i] for r in rows.values() if r[i] is not None]
        out.append(sum(v) / len(v) if v else None)
    return out
rec_pub = {k: v for k, v in rec_priv.items() if k != 'mep'}
rec_pub['headAvg'] = head_avg(rowsrec)
P_priv = dict(P_live); P_priv[DATE] = rec_priv
P_pub = get(pub_html, 'PROGRESS_DAYS'); P_pub = dict(P_pub); P_pub[DATE] = rec_pub

# ---- private html ----
h = live_html
for n, o in [('DATA', DATA), ('MEP', MEP), ('GM', GM), ('ELEV', {'plaster': ELEV_PLASTER, 'plaster_court': ELEV_COURT}),
             ('PROGRESS_DAYS', P_priv)]:
    h = put(h, n, o)
MEP_ROOM_priv = {'items': MEP_ROOM_ITEMS, 'sections': MEP_ROOM_SECTIONS, 'rooms': MEP_ROOM_RAW}
h = put(h, 'MEP_ROOM', MEP_ROOM_priv)
open('site_private.html', 'w', encoding='utf8').write(h)

# ---- public html ----
p = pub_html
for n, o in [('DATA', DATA), ('MEP', MEP), ('GM', GM), ('ELEV', {'plaster': ELEV_PLASTER, 'plaster_court': ELEV_COURT}),
             ('PROGRESS_DAYS', P_pub)]:
    p = put(p, n, o)
p = put(p, 'MEP_ROOM', {'items': MEP_ROOM_ITEMS, 'sections': MEP_ROOM_SECTIONS, 'rooms': {}})
open('site_public.html', 'w', encoding='utf8').write(p)

json.dump({'DATA': DATA, 'MEP': MEP, 'GM': GM, 'ELEV': {'plaster': ELEV_PLASTER, 'plaster_court': ELEV_COURT},
           'MEP_ROOM_items': MEP_ROOM_ITEMS, 'rec_pub_headAvg': rec_pub['headAvg']},
          open('site_data_new.json', 'w'), ensure_ascii=False)
print('ok; cols', len(cols), 'rows', len(rows), 'mep items', len(MEP_ROOM_ITEMS), 'records', list(P_priv.keys()))
