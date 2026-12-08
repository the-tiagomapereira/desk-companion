"""Turn Marisco's Character Snapshot (and, optionally, the Item Value Scanner's auction list) into data/chars.json.

Usage: python3 export_chars.py <MariscosCharSnapshot.lua> <out.json> [MariscosItemValueScanner.lua]

The scanner file is only used to count each character's auctions that are still running or have ended
(an ended auction means mail is waiting: the gold, or the item coming back).
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from luaparse import parse

SNAP, OUT = sys.argv[1], sys.argv[2]
IVS = sys.argv[3] if len(sys.argv) > 3 else None

snap = parse(open(SNAP, encoding='utf-8', errors='replace').read()).get('MariscosCharSnapshot_DB', {})

auctions = {}
if IVS and os.path.exists(IVS):
    db = parse(open(IVS, encoding='utf-8', errors='replace').read())
    r = db.get('MariscosIVS_History', {}).get('realms', {}).get('All characters', {})
    for who, a in (r.get('sales', {}).get('active') or {}).items():
        ends = []
        for x in (a.get('list') or {}).values():
            if isinstance(x, dict) and x.get('seen') is not None and x.get('left') is not None:
                ends.append(int(x['seen']) + int(x['left']))
        auctions[who.lower()] = sorted(ends)

chars = []
for key, c in (snap.get('chars') or {}).items():
    if not isinstance(c, dict): continue
    first = (c.get('name') or key).split(' ')[0].split('-')[0].lower()
    m = c.get('mail') or {}
    p = c.get('played') or {}
    chars.append({
        'name': c.get('name') or key, 'class': c.get('class'), 'race': c.get('race'), 'faction': c.get('faction'),
        'level': c.get('level'), 'xp': c.get('xp') or 0, 'xpMax': c.get('xpMax') or 0, 'rested': c.get('rested') or 0,
        'resting': bool(c.get('resting')), 'zone': c.get('zone') or '', 'subZone': c.get('subZone') or '',
        'money': c.get('money') or 0,
        'mail': {'unread': bool(m.get('unread')), 'count': m.get('count'), 'seen': m.get('seen')},
        'played': p.get('total'), 'lastSeen': c.get('lastSeen'), 'lastLogout': c.get('lastLogout') or c.get('lastSeen'),
        'auctions': auctions.get(first, []),
    })
chars.sort(key=lambda x: (-(x['level'] or 0), x['name']))
out = {'chars': chars, 'money': sum(c['money'] for c in chars),
       'saved': max([c['lastSeen'] or 0 for c in chars] or [0])}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('ok', OUT, len(chars), 'characters')
