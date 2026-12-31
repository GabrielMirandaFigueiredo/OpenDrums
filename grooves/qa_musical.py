#!/usr/bin/env python3
"""QA musical (juizes) da biblioteca expandida: contagens, arquivos, MIDI,
notas fora do mapa do plugin, clones e assinaturas de genero conferidas
na grade (samba autentico, one drop, dembow, clave, baiao, bulerias...)."""
import json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from build_grooves import GROOVES, GM

HERE = os.path.dirname(os.path.abspath(__file__))
index = json.load(open(os.path.join(HERE, 'index.json')))
docs = {e['json']: json.load(open(os.path.join(HERE, e['json']))) for e in index}
fails = []
def check(cond, msg):
    if not cond: fails.append(msg)

fam = Counter((e['genre'], e['family']) for e in index)
genres = Counter(e['genre'] for e in index)
sec = Counter(e['section'] for e in index)
print(f"variantes={len(index)} familias={len(fam)} generos={len(genres)}")
print("por secao:", dict(sec))
print("fills total:", sec['Fills'], "| fills extras (04-11):",
      sum(1 for e in index if e['section'] == 'Fills' and e['variant'] > 3))
check(len(index) == 4608, f"total {len(index)} != 4608")
check(len(fam) == 144 and all(v == 32 for v in fam.values()), "familias != 144x32")
check(len(genres) == 31, f"generos {len(genres)} != 31")

def hits(doc):
    return {(b, i, p) for b, bar in enumerate(doc['grid'])
            for p, g in bar.items() for i, c in enumerate(g) if c != '.'}

notes = Counter()
for e in index:
    doc = docs[e['json']]
    raw = open(os.path.join(HERE, e['midi']), 'rb').read()
    check(raw[:4] == b'MThd' and raw[14:18] == b'MTrk', f"MIDI invalido {e['midi']}")
    check(len(doc['events']) == len(hits(doc)) == e['events'], f"eventos {e['json']}")
    check(doc['bars'] == (1 if e['section'] in ('Fills', 'Pickups') else 2),
          f"compassos {e['json']}")
    S = 12 if e['meter'] in ('6/8', '3/4') else 16
    check(all(len(g) == S for bar in doc['grid'] for g in bar.values()),
          f"grade {e['json']}")
    for ev in doc['events']:
        notes[ev['midi_note']] += 1
        check(35 <= ev['midi_note'] <= 57, f"nota fora do mapa {ev} {e['json']}")
        check(ev['midi_note'] == GM[ev['piece']], f"nota!=GM {e['json']}")
        check(0.05 <= ev['velocity'] <= 0.98, f"velocity {e['json']}")
        check(abs(ev['timing_offset_ms']) <= 25, f"offset {e['json']}")
print("notas MIDI usadas:", sorted(notes), "| fora do mapa 35-57:",
      [n for n in notes if not 35 <= n <= 57])

# clones dentro de genero+secao (entre familias tambem)
groups = defaultdict(list)
for e in index: groups[(e['genre'], e['section'])].append(e)
clones, min_jac, worst = 0, 1.0, None
for key, es in groups.items():
    hs = [hits(docs[e['json']]) for e in es]
    seen = {}
    for e, h in zip(es, hs):
        k = frozenset(h)
        if k in seen:
            clones += 1
            if clones <= 10: print("CLONE", seen[k], e['json'])
        seen[k] = e['json']
    for i in range(len(hs)):
        for j in range(i + 1, len(hs)):
            d = 1 - len(hs[i] & hs[j]) / len(hs[i] | hs[j])
            if d < min_jac: min_jac, worst = d, (es[i]['json'], es[j]['json'])
print(f"clones genero+secao: {clones} | Jaccard min: {min_jac:.3f} {worst}")
check(clones == 0, f"{clones} clones")

def grid(genre, family, section, var=1):
    e = [x for x in index if x['genre'] == genre and x['family'] == family
         and x['section'] == section and x['variant'] == var][0]
    return docs[e['json']]['grid']
def steps(bar, piece):
    return [i for i, c in enumerate(bar.get(piece, '')) if c != '.']

# --- juiz samba: marcacao no 2, resposta no 1, teleco partido alto, caixa 4a
for famname in ('Samba de Enredo', 'Pagode', 'Samba Partido Alto',
                'Samba Escola Leve', 'Samba de Roda'):
    for section in ('Verse', 'Chorus', 'Fills'):
        for var in (1, 2, 3):
            for bar in grid('Samba', famname, section, var):
                check(4 in steps(bar, 'surdo1') or 12 in steps(bar, 'surdo1'),
                      f"samba sem marcacao {famname} {section} {var}")
    v = grid('Samba', famname, 'Verse', 1)[0]
    check(steps(v, 'tamborim') == [0, 3, 6, 9, 11, 14],
          f"teleco {famname}: {steps(v, 'tamborim')}")
    check(all(v['caixa'][i] in 'Xx' for i in (3, 7, 11, 15) if i < len(v['caixa'])),
          f"caixa acento 4a {famname}: {v.get('caixa')}")
kit = grid('Samba', 'Samba no Kit', 'Verse', 1)[0]
check(steps(kit, 'rim') == [0, 3, 6, 9, 11, 14], "samba no kit: rim teleco")
check(steps(kit, 'hatfoot') == [2, 6, 10, 14], "samba no kit: pe chimbal 3a")
print("juiz samba: marcacao/teleco/caixa-4a/pe-de-chimbal conferidos")

# --- juizes de genero (assinatura na variante 01 do verso)
sig = [
 ('Reggae', 'One Drop', lambda b: steps(b, 'kick') == [8] and steps(b, 'rim') == [8]),
 ('Trap', 'Trap Clássico', lambda b: steps(b, 'clap') == [8]),
 ('Eletrônica', 'House', lambda b: steps(b, 'kick') == [0, 4, 8, 12]
  and steps(b, 'hatopen') == [2, 6, 10, 14]),
 ('Disco', 'Disco Clássica', lambda b: steps(b, 'hatopen') == [2, 6, 10, 14]),
 ('Reggaeton', 'Dembow Clássico', lambda b: steps(b, 'clap') == [3, 6, 11, 14]),
 ('Salsa', 'Salsa Clave 3-2', lambda b: steps(b, 'rim') == [0, 3, 6, 10, 12]),
 ('Forró', 'Baião Clássico', lambda b: steps(b, 'kick')[:3] == [0, 3, 6]),
 ('Country', 'Train Beat', lambda b: len(steps(b, 'snare')) == 16),
 ('Flamenco', 'Bulerías', lambda b: steps(b, 'floor') == [2, 5, 7, 9, 11]),
 ('Hip Hop', 'Boom Bap', lambda b: steps(b, 'kick') == [0, 7, 10]
  and steps(b, 'snare') == [4, 12]),
 ('Eletrônica', 'Drum and Bass', lambda b: steps(b, 'kick') == [0, 10]),
]
for genre, family, fn in sig:
    ok = fn(grid(genre, family, 'Verse', 1)[0])
    print(f"assinatura {genre}/{family}: {'OK' if ok else 'FALHOU'}")
    check(ok, f"assinatura {genre}/{family}")

# desenho original das 18 aprovadas (samba refeito entra aqui: fonte nova)
by_name = {g['name']: g for g in GROOVES}
secmap = {'Intro': 'intro', 'Verse': 'verse', 'Chorus': 'chorus', 'Fills': 'fill'}
checked = 0
for e in index:
    if e['original_family'] and e['variant'] == 1 and e['section'] in secmap \
            and e['family'] in by_name:
        check(docs[e['json']]['grid'] == by_name[e['family']]['sections'][secmap[e['section']]],
              f"original {e['family']} {e['section']}")
        checked += 1
print(f"desenho-fonte conferido em {checked} variantes 01")

ev = [e['events'] for e in index]
print(f"eventos/variante min={min(ev)} media={sum(ev)/len(ev):.1f} max={max(ev)}")
if fails:
    print(f"\nFALHAS ({len(fails)}):")
    for f in fails[:30]: print(" -", f)
    sys.exit(1)
print("\nQA OK")
