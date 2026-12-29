#!/usr/bin/env python3
"""Aplica calibracao-studio-kit.json no kit.json do pack (idempotente:
reaplicar após reconversão restaura a calibração; áudio intocado).
Atualiza a linha do kit.json no manifest.sha256."""
import hashlib, json, os, sys
ROOT = os.path.expanduser('~/workspace/opendrums')
pack = sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/packs/studio-kit'
cal = json.load(open(f'{ROOT}/calibracao/calibracao-studio-kit.json'))
kit_path = os.path.join(pack, 'kit.json')
kit = json.load(open(kit_path))
stem_gain = cal['stem_gain_db']
n_stems = 0
for piece in kit['pieces']:
    cp = cal['pieces'][piece['id']]
    piece['gain_db'] = cp['gain_db']
    for art in piece['articulations']:
        art['gain_db'] = cp['articulations'][art['id']]['gain_db']
        for layer in art['layers']:
            for take in layer['takes']:
                for s in take['stems']:
                    key = f"{s['role']}:{s['name']}"
                    s['gain_db'] = stem_gain.get(key, stem_gain[s['role']])
                    n_stems += 1
kit['calibration'] = {
    'date': cal['date'], 'doc': 'CALIBRACAO-GANHOS.md',
    'reference': cal['reference'], 'correction_db': cal['correction_db'],
    'note': 'gain_db de peca/articulacao/stem calibrados; audio sem normalizacao/EQ/trim',
}
text = json.dumps(kit, indent=1, ensure_ascii=False)
open(kit_path, 'w').write(text)
digest = hashlib.sha256(text.encode()).hexdigest()
man_path = os.path.join(pack, 'manifest.sha256')
if os.path.exists(man_path):
    lines = []
    for line in open(man_path):
        parts = line.split()
        if len(parts) == 2 and parts[1] == 'kit.json':
            line = f'{digest}  kit.json\n'
        lines.append(line)
    open(man_path, 'w').writelines(lines)
print(f'aplicado em {pack}: {len(kit["pieces"])} pecas, {n_stems} stems, kit.json sha256 {digest[:12]}')
