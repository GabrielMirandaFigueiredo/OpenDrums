#!/usr/bin/env python3
"""Solver da calibração de ganhos do Studio Kit (CALIBRACAO-GANHOS.md).

Entrada: medicao-proposta.csv (takes somados com mapa de mic proposto:
OH/room -5, bleed -18, kick-back -3, snare-bottom -5, resto 0).
Saída: calibracao-studio-kit.json com gain_db de peça/articulação/stem.

Método: pico mediano da camada do topo (velocity 127, pan padrão) da
articulação principal -> alvo por família (equilíbrio musical, NÃO
normalização igual: chimbal/ride ficam abaixo de bumbo/caixa).
Articulações: alvo relativo à principal, com teto de trim [-6,+16] dB
para não apagar o caráter nem levantar ruído de articulação suave.
"""
import csv, json, os, statistics as st, sys
ROOT = os.path.expanduser('~/workspace/opendrums')
MAIN = {'kick':'hit','snare':'hit','tom1':'hit','floor1':'hit','floor2':'hit',
        'hihat':'closed','crash1':'hit','crash2':'hit','ride':'hit'}
# alvo de pico somado (dBFS, vel 127, master/faders unity)
TARGET = {'kick':-11.0,'snare':-10.5,'tom1':-12.0,'floor1':-11.5,'floor2':-11.0,
          'hihat':-16.0,'crash1':-12.5,'crash2':-13.5,'ride':-15.0}
# alvo de pico da articulação relativo à principal da peça (dB)
ART_OFFSET = {
 ('kick','hit-contact'):+0.5,
 ('snare','rimshot'):-3.5, ('snare','sidestick'):-6.0,
 ('snare','whisker'):-12.0, ('snare','circle-whisker'):-20.0,
 ('tom1','whisker'):-12.0, ('floor1','whisker'):-12.0, ('floor2','whisker'):-12.0,
 ('hihat','closed-tip'):-4.0, ('hihat','open'):+1.0, ('hihat','open-tip'):-3.0,
 ('hihat','semi-open'):+1.5, ('hihat','pedal'):-3.5,
 ('hihat','closed-whisker'):-14.0, ('hihat','open-whisker'):-8.0,
 ('crash1','tip'):-3.0, ('crash1','whisker'):-16.0,
 ('crash2','tip'):-3.0, ('crash2','whisker'):-16.0,
 ('ride','shank'):+2.5, ('ride','bell'):+1.5, ('ride','shank-bell'):+3.0,
 ('ride','bell-chain'):+1.5, ('ride','tip-chain'):-2.0,
 ('ride','rest'):-14.0, ('ride','whisker'):-18.0,
}
STEM_GAIN = {'overhead':-5.0,'room':-5.0,'bleed':-18.0,
             'close:kick-back':-3.0,'close:snare-bottom':-5.0,'close':0.0}
CORRECTION_DB = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0  # ciclo de correção (uniforme)

rows = list(csv.DictReader(open(f'{ROOT}/calibracao/medicao-proposta.csv')))
# camada do topo = maior vel_max por peça/art
top = {}
for r in rows:
    k = (r['piece'], r['art'])
    top[k] = max(top.get(k, 0), int(r['vel_max']))
med = {}
for k, vmax in top.items():
    sel = [r for r in rows if (r['piece'], r['art']) == k and int(r['vel_max']) == vmax]
    med[k] = {f: st.median(float(r[f]) for r in sel)
              for f in ('peak_db','rms_db','rms100_db','rms300_db')}
    med[k]['n_takes'] = len(sel)

pieces, report = {}, []
for piece, main_art in MAIN.items():
    m = med[(piece, main_art)]
    gain = round(TARGET[piece] - m['peak_db'] + CORRECTION_DB, 2)
    gain = max(-12.0, min(12.0, gain))
    pieces[piece] = {'gain_db': gain, 'main_articulation': main_art,
                     'target_peak_dbfs': TARGET[piece] + CORRECTION_DB,
                     'measured_peak_dbfs': m['peak_db'], 'articulations': {}}
    report.append(f"{piece:7s} principal {main_art:12s} pico medido {m['peak_db']:6.2f} "
                  f"rms100 {m['rms100_db']:6.2f} -> gain {gain:+.2f} dB (alvo {TARGET[piece]+CORRECTION_DB:.1f})")
    for (p, art), mm in sorted(med.items()):
        if p != piece: continue
        if art == main_art:
            trim = 0.0
        else:
            off = ART_OFFSET.get((p, art))
            if off is None:
                print('SEM OFFSET DEFINIDO:', p, art); sys.exit(1)
            want = TARGET[piece] + CORRECTION_DB + off
            trim = round(max(-6.0, min(16.0, want - (mm['peak_db'] + gain))), 2)
        final = mm['peak_db'] + gain + trim
        pieces[piece]['articulations'][art] = {
            'gain_db': trim, 'measured_peak_dbfs': mm['peak_db'],
            'final_peak_dbfs': round(final, 2), 'rms100_dbfs': mm['rms100_db'],
            'final_rms100_dbfs': round(mm['rms100_db'] + gain + trim, 2)}
        if art != main_art:
            report.append(f"  {art:16s} pico {mm['peak_db']:6.2f} trim {trim:+6.2f} -> {final:6.2f} "
                          f"(rms100 final {mm['rms100_db']+gain+trim:6.2f})")
out = {
 'kit': 'studio-kit', 'date': '2026-12-28', 'correction_db': CORRECTION_DB,
 'reference': 'velocity 127, camada do topo, pan padrao, micGain/faders/master unity, 44.1 kHz',
 'stem_gain_db': STEM_GAIN, 'pieces': pieces,
 'motor': {'velocity_curve_exp': 0.35, 'layer_floor_gain': 0.82,
           'mic_gain_default_db': {'close':0,'overhead':0,'room':0,'bleed':0}},
}
json.dump(out, open(f'{ROOT}/calibracao/calibracao-studio-kit.json','w'),
          ensure_ascii=False, indent=1)
print('\n'.join(report))
print('-> calibracao/calibracao-studio-kit.json')
