#!/usr/bin/env python3
"""Eventos CSV p/ render_ab: levada humanizada aprovada + pior caso + sweep."""
import json, os
ROOT=os.path.expanduser('~/workspace/opendrums')
MAP={'kick':('kick','hit'),'snare':('snare','hit'),'rim':('snare','sidestick'),
 'hat':('hihat','closed'),'hatopen':('hihat','open'),'hatfoot':('hihat','pedal'),
 'ride':('ride','hit'),'ridebell':('ride','bell'),'crash':('crash1','hit'),
 'tom1':('tom1','hit'),'tom2':('floor1','hit'),'floor':('floor2','hit')}
g=json.load(open(f'{ROOT}/grooves/humanizados/01-rock-estrada.json'))
rows=[]
for e in g['events']:
    piece,art=MAP[e['piece']]
    rows.append((e['time_sec'],piece,art,max(1,round(e['velocity']*127))))
rows.sort()
with open(f'{ROOT}/calibracao/eventos-rock-estrada.csv','w') as f:
    f.write('# Rock Estrada humanizado (grooves/humanizados/01), vel 0..1 -> MIDI\n')
    for r in rows: f.write(f'{r[0]:.4f},{r[1]},{r[2]},{r[3]}\n')
print('groove',len(rows),'eventos, ultimo',rows[-1][0])
# pior caso: tudo junto vel 127, repetido 3x (RR varia), + crash2/floor
worst=[]
for i,t in enumerate([0.5,3.5,6.5]):
    for piece,art in [('kick','hit'),('snare','hit'),('crash1','hit'),('hihat','open'),('floor2','hit')]:
        worst.append((t,piece,art,127))
with open(f'{ROOT}/calibracao/eventos-pior-caso.csv','w') as f:
    f.write('# kick+snare+crash+hat aberto+surdo simultaneos vel127 x3\n')
    for r in worst: f.write(f'{r[0]},{r[1]},{r[2]},{r[3]}\n')
# sweep de velocity: caixa, bumbo, chimbal (fronteiras de camada incluidas)
sweep=[]; t=0.5
for piece,art in [('snare','hit'),('kick','hit'),('hihat','closed')]:
    for vel in [10,20,31,32,47,48,63,64,79,80,95,96,111,112,127]:
        sweep.append((round(t,2),piece,art,vel)); t+=0.7
    t+=0.7
with open(f'{ROOT}/calibracao/eventos-sweep.csv','w') as f:
    f.write('# sweep velocity caixa/bumbo/chimbal\n')
    for r in sweep: f.write(f'{r[0]},{r[1]},{r[2]},{r[3]}\n')
print('pior caso',len(worst),'sweep',len(sweep))
