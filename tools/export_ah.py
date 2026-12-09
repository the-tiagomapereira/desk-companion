"""Turn Marisco's Item Value Scanner SavedVariables into data/ah.json for the desk display.

Usage: python3 export_ah.py <MariscosItemValueScanner.lua> <out.json>

Same week rule as the addon: median of the last 2 days vs median of 5-8 days ago.
No character names are exported: only item names, prices and totals.
"""
import os, re, sys, json, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from luaparse import parse

SRC, OUT = sys.argv[1], sys.argv[2]
db = parse(open(SRC, encoding='utf-8', errors='replace').read())
r = db['MariscosIVS_History']['realms']['All characters']
D = 86400
b36 = lambda s: int(s, 36)
scans = r['scans']; L = max(scans); tL = scans[L]


def series(iid):
    out = []
    for _, chunk in sorted(r['items'].get(iid, {}).items()):
        for e in chunk.split(';'):
            if not e: continue
            s, p, q = e.split(':'); s = b36(s)
            if s in scans: out.append((scans[s], b36(p), b36(q), s))
    out.sort(); return out


def name(iid):
    v = r['names'].get(iid)
    if not v: return None, 1
    q, n = v.split(':', 1); return n, int(q)


def week(sr):
    a = [p for t, p, q, s in sr if t >= tL - 2*D]
    b = [p for t, p, q, s in sr if tL - 8*D <= t <= tL - 5*D]
    if len(a) < 2 or len(b) < 2: return None
    ma, mb = st.median(a), st.median(b)
    return None if mb <= 0 else (ma - mb) / mb * 100


def now_price(sr):
    for t, p, q, s in reversed(sr):
        if t >= tL - 14*D: return p, q, s == L
    return None, 0, False


def rnd(c): return None if c is None else round(c, 1)


def item_row(iid, sr=None):
    sr = sr or series(iid); n, q = name(iid); p, qty, listed = now_price(sr)
    return {'id': iid, 'name': n or ('Item #%d' % iid), 'q': q, 'price': p, 'qty': qty, 'listed': listed,
            'ch7': rnd(week(sr)), 'spark': [[t, p2] for t, p2, q2, s in sr if t >= tL - 14*D]}


# realm price index (full scans only; first full scan = 100)
idx = sorted((scans[i], v) for i, v in r.get('idxAll', {}).items() if i in scans and v)
idxp = sorted((scans[i], v) for i, v in r.get('idxProf', {}).items() if i in scans and v)


def idx_change(ser):
    if not ser: return None
    now = ser[-1][1]; past = [v for t, v in ser if t <= tL - 7*D]
    return None if not past else round((now - past[-1]) / past[-1] * 100, 1)


# which items count as profession materials (the addon asks the game; here: its well-known list + names)
NOTABLE = {12360, 12363, 12359, 10620, 11371, 6037, 3860, 3858, 13468, 14047, 14342, 14256, 14344, 16203, 16204,
           7078, 7076, 7080, 12808, 12803, 7068, 12811, 8170, 12810, 13463, 13465, 13467, 8846, 7910, 12800}
MAT = re.compile(r"\b(ore|bar|cloth|bolt|leather|hide|scale|essence|dust|shard|crystal|stone|lotus|leaf|weed|bloom|root|moss|"
                 r"thistle|kingsblood|gromsblood|dreamfoil|silversage|icecap|sungrass|fadeleaf|goldthorn|khadgar's whisker|"
                 r"arthas' tears|pearl|ruby|sapphire|emerald|diamond|opal|citrine|aquamarine|jade|agate|malachite|tigerseye|"
                 r"shadowgem|meat|fish|flesh|spices|vial|flux|thread|dye|salt|orb|silk|wool|linen|mageweave|runecloth|felcloth|"
                 r"mooncloth|elemental|fire|earth|water|air|heart|globe|ichor|venom|scorpid|blood|wing|scales|bone|tooth|claw|"
                 r"fang|feather|egg|nugget|powder|oil|coal|deeprock|sand|bloodvine)s?\b", re.I)
NOT = re.compile(r"writ|shirt|anti-venom|cooked|waylaid crate|recipe|pattern|plans|formula|schematic|manual|book|key|journal|"
                 r"libram|volume|amulet|ring|slippers|boots|bracers|gloves|belt|helm|cloak|shoulders|pants|robe|vest|tunic|"
                 r"sword|axe|mace|dagger|staff|bow|gun|shield|wand|card|ace of|deck|potion|elixir|flask|scroll|"
                 r"armor|cuffs|leggings|gauntlets|sash|cap|hood|mantle|spaulders|jerkin|girdle|wraps|sandals|treads|"
                 r"bindings|wristguards|bracer|cord|britches|kilt|trousers|tabard|shirt|cape|crown|circlet|mask|visor|"
                 r"pauldrons|breastplate|hauberk|harness|chestpiece|handguards|mitts|greaves|sabatons|stompers|choker|band|signet|charm|trinket|page|green hills", re.I)
relevant = set(NOTABLE) | {i for i, on in r.get('watch', {}).items() if on}
for c in r.get('chars', {}).values():
    for k in ('bags', 'bank'): relevant |= set((c.get(k) or {}).keys())
for s_ in r.get('sales', {}).get('list', {}).values():
    if isinstance(s_, dict) and s_.get('id'): relevant.add(s_['id'])


def is_mat(iid):
    n = name(iid)[0] or ''
    if NOT.search(n): return False
    return iid in NOTABLE or iid in relevant or bool(MAT.search(n))


# movers: steadily traded materials (seen in most scans of the last 8 days, 20+ listed on average,
# 50c+ in both windows, not jumping around wildly in the older window)
nscans = len([s for s in scans if scans[s] >= tL - 8*D])
movers = []
for iid in r['items']:
    if not is_mat(iid): continue
    sr = series(iid); wk = [x for x in sr if x[0] >= tL - 8*D]
    if len(wk) < max(6, int(nscans * 0.8)): continue
    if st.mean(q for _, _, q, _ in wk) < 20: continue
    p, qty, listed = now_price(sr)
    if not p or not listed: continue
    a = [x[1] for x in sr if x[0] >= tL - 2*D]; b = [x[1] for x in sr if tL - 8*D <= x[0] <= tL - 5*D]
    if len(a) < 2 or len(b) < 2 or min(st.median(a), st.median(b)) < 50: continue
    if len(b) >= 3 and st.pstdev(b) / st.mean(b) > 0.5: continue
    c = week(sr)
    if c is None or abs(c) < 3 or abs(c) > 400: continue
    movers.append((c, iid, sr))
movers.sort(key=lambda x: x[0])
fallers = [item_row(i, s) for c, i, s in movers[:6] if c < 0]
risers = [item_row(i, s) for c, i, s in movers[::-1][:6] if c > 0]

watched = [item_row(i) for i, on in r.get('watch', {}).items() if on]
watched.sort(key=lambda x: -(x['price'] or 0))

# everything held across characters (tradeable only), valued at the latest price
held = {}
for c in r.get('chars', {}).values():
    for k in ('bags', 'bank'):
        for iid, n in (c.get(k) or {}).items(): held[iid] = held.get(iid, 0) + n
hold_rows = []
for iid, n in held.items():
    sr = series(iid); p, _, _ = now_price(sr)
    if p:
        nm, q = name(iid)
        hold_rows.append({'id': iid, 'name': nm or ('Item #%d' % iid), 'q': q, 'n': n, 'price': p, 'value': p * n,
                          'ch7': rnd(week(sr))})
hold_rows.sort(key=lambda x: -x['value'])
hv = sorted((scans[i], int(v.split(':')[1])) for i, v in r.get('heldValue', {}).items() if v and i in scans)

# your sales (net, after the AH cut)
sales = [s for s in r.get('sales', {}).get('list', {}).values() if isinstance(s, dict) and s.get('t')]
def sname(s): return s.get('name') or name(s.get('id'))[0] or 'Unknown item'
def window(days): return [s for s in sales if s['t'] >= tL - days*D]
top = {}
for s in window(30): top[sname(s)] = top.get(sname(s), 0) + (s.get('net') or 0)
day_net = {}
for s in window(14):
    d = (s['t'] - (tL - 14*D)) // D
    day_net[d] = day_net.get(d, 0) + (s.get('net') or 0)

out = {
    'lastScan': tL, 'scanItems': r.get('scanItems', {}).get(L), 'scans': len(scans),
    'days': round((tL - scans[min(scans)]) / D, 1),
    'index': {'now': idx[-1][1] if idx else None, 'ch7': idx_change(idx),
              'prof': idxp[-1][1] if idxp else None, 'profCh7': idx_change(idxp),
              'series': [[t, v] for t, v in idx if t >= tL - 30*D],
              'profSeries': [[t, v] for t, v in idxp if t >= tL - 30*D]},
    'watched': watched, 'risers': risers, 'fallers': fallers,
    'holdings': {'total': sum(h['value'] for h in hold_rows), 'items': len(hold_rows), 'top': hold_rows[:6],
                 'series': [[t, v] for t, v in hv if t >= tL - 30*D]},
    'sales': {'net30': sum(s.get('net') or 0 for s in window(30)), 'n30': len(window(30)),
              'net7': sum(s.get('net') or 0 for s in window(7)), 'n7': len(window(7)),
              'top': [{'name': k, 'net': v} for k, v in sorted(top.items(), key=lambda x: -x[1])[:5]],
              'daily': [day_net.get(d, 0) for d in range(14)]},
}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('ok', OUT, os.path.getsize(OUT), 'bytes')
