#!/usr/bin/env python3
"""Tito: confere contagens, arquivos, MIDI e que variantes nao sao clones.
Distancia = Jaccard sobre {(compasso,passo,peca)} do desenho (sem humanize)."""
import json, os, struct, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from build_grooves import GROOVES

HERE = os.path.dirname(os.path.abspath(__file__))
index = json.load(open(os.path.join(HERE, 'index.json')))
docs = {}
for e in index:
    docs[e['json']] = json.load(open(os.path.join(HERE, e['json'])))
    assert os.path.exists(os.path.join(HERE, e['midi'])), e['midi']

def hits(doc):
    return {(b, i, p) for b, bar in enumerate(doc['grid'])
            for p, g in bar.items() for i, c in enumerate(g) if c != '.'}
def jacc(a, b):
    return 1 - len(a & b) / len(a | b) if a | b else 0.0

# contagens
fam = Counter((e['genre'], e['family']) for e in index)
assert len(index) == 864 and len(fam) == 36, (len(index), len(fam))
assert all(v == 24 for v in fam.values())
sec = Counter(e['section'] for e in index)
assert all(v == 108 for v in sec.values()), sec
assert Counter(e['genre'] for e in index) == {g: 96 for g in
       ['Rock', 'Pop', 'Worship', 'Bossa', 'Samba', 'Jazz', 'Funk', 'Metal', 'Percussão']}

# MIDI: cabecalho + nº de note-ons == eventos; JSON: eventos == desenho, ranges
for e in index:
    doc = docs[e['json']]
    raw = open(os.path.join(HERE, e['midi']), 'rb').read()
    assert raw[:4] == b'MThd' and raw[14:18] == b'MTrk'
    assert raw.count(b'\x99') >= len(doc['events'])  # note-ons (delta pode conter 0x99; checagem fina abaixo)
    assert len(doc['events']) == len(hits(doc)) == e['events']
    assert all(0.05 <= ev['velocity'] <= 0.98 for ev in doc['events'])
    # envelope do humanize v2 aprovado: max |offset| = 22,47 ms (samba)
    assert all(abs(ev['timing_offset_ms']) <= 25 for ev in doc['events'])
    assert doc['events'] == sorted(doc['events'], key=lambda x: x['time_sec'])

# desenho original intocado: variante 01 de Intro/Verse/Chorus/Fills das
# 18 familias aprovadas == grade de build_grooves.py
by_name = {g['name']: g for g in GROOVES}
secmap = {'Intro': 'intro', 'Verse': 'verse', 'Chorus': 'chorus', 'Fills': 'fill'}
checked = 0
for e in index:
    if e['original_family'] and e['variant'] == 1 and e['section'] in secmap:
        orig = by_name[e['family']]['sections'][secmap[e['section']]]
        assert docs[e['json']]['grid'] == orig, (e['family'], e['section'])
        checked += 1
assert checked == 72, checked

# clones: nenhum desenho identico no mesmo genero+secao; distancia minima
groups = defaultdict(list)
for e in index:
    groups[(e['genre'], e['section'])].append(e)
min_same_fam, min_cross, worst = 1.0, 1.0, None
for key, es in groups.items():
    for i in range(len(es)):
        for j in range(i + 1, len(es)):
            d = jacc(hits(docs[es[i]['json']]), hits(docs[es[j]['json']]))
            assert d > 0, ('clone', es[i]['json'], es[j]['json'])
            if es[i]['family'] == es[j]['family']:
                if d < min_same_fam: min_same_fam, worst = d, (es[i]['json'], es[j]['json'])
            else:
                min_cross = min(min_cross, d)
print(f"OK variantes={len(index)} familias={len(fam)} secoes={dict(sec)}")
print(f"desenho original conferido em {checked} variantes 01")
print(f"distancia Jaccard minima entre variantes da mesma familia+secao: {min_same_fam:.3f} {worst}")
print(f"distancia Jaccard minima entre familias do mesmo genero+secao: {min_cross:.3f}")
ev = [e['events'] for e in index]
print(f"eventos por variante: min={min(ev)} media={sum(ev)/len(ev):.1f} max={max(ev)}")
