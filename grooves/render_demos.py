#!/usr/bin/env python3
"""Demos MP3/WAV da biblioteca p/ Gabriel julgar: sintese clara por peca
(sem samples do kit -- o julgamento e do desenho/levada, nao do timbre).
Gera: samba antes/depois + 1 MP3 por genero novo (4 familias, verso+refrao)
+ 1 MP3 por genero existente expandido. Manifesto com tempos de cada trecho.
"""
import json, os, subprocess, sys, wave
import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'demos', 'biblioteca-expandida')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
_cache = {}

def _env(n, decay):
    t = np.arange(n) / SR
    return np.exp(-t / decay)

def _tone(freq0, freq1, dur, decay, gain=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = freq0 + (freq1 - freq0) * (1 - np.exp(-t * 30))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return gain * np.sin(ph) * _env(n, decay)

def _noise(dur, decay, hp=0.0, gain=1.0):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    if hp:  # passa-altas simples por diferenca ponderada
        y = np.empty(n); prev = 0.0
        for i in range(n):
            y[i] = x[i] - hp * prev; prev = x[i]
        x = y
    return gain * x * _env(n, decay)

def _bell(freq, dur=0.35, gain=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2*np.pi*freq*t) + 0.6*np.sin(2*np.pi*freq*2.76*t)
         + 0.3*np.sin(2*np.pi*freq*5.4*t))
    return gain * x * _env(n, 0.12)

def _mix(a, b):
    n = max(len(a), len(b)); out = np.zeros(n)
    out[:len(a)] += a; out[:len(b)] += b; return out

def voice(piece):
    if piece in _cache: return _cache[piece]
    v = {
     'kick': _tone(130, 45, 0.35, 0.09, 1.0),
     'surdo1': _tone(95, 42, 0.5, 0.16, 1.0),
     'surdo2': _tone(140, 70, 0.4, 0.12, 0.9),
     'surdo3': _tone(190, 95, 0.3, 0.09, 0.85),
     'floor': _tone(120, 60, 0.4, 0.12, 0.9),
     'tom1': _tone(210, 130, 0.3, 0.09, 0.8),
     'tom2': _tone(170, 100, 0.32, 0.10, 0.85),
     'snare': _mix(_noise(0.18, 0.05, 0.4, 0.8), _tone(190, 150, 0.12, 0.04, 0.5)),
     'caixa': _mix(_noise(0.14, 0.035, 0.5, 0.75), _tone(240, 190, 0.08, 0.03, 0.35)),
     'rim': _noise(0.05, 0.012, 0.6, 0.9),
     'clap': _noise(0.22, 0.07, 0.3, 0.8),
     'hat': _noise(0.06, 0.018, 0.92, 0.55),
     'hatopen': _noise(0.4, 0.14, 0.92, 0.5),
     'hatfoot': _noise(0.05, 0.015, 0.85, 0.6),
     'ride': _mix(_bell(620, 0.5, 0.28), _noise(0.3, 0.1, 0.9, 0.2)),
     'ridebell': _bell(840, 0.45, 0.4),
     'crash': _noise(1.2, 0.4, 0.85, 0.7),
     'tamborim': _mix(_noise(0.07, 0.02, 0.7, 0.85), _tone(900, 700, 0.05, 0.02, 0.25)),
     'shaker': _noise(0.09, 0.03, 0.8, 0.45),
     'agogo': _bell(587, 0.4, 0.55),
     'agogo_hi': _bell(880, 0.35, 0.5),
     'repique': _mix(_tone(320, 220, 0.18, 0.06, 0.8), _noise(0.08, 0.03, 0.4, 0.4)),
     'cajon_bass': _tone(110, 55, 0.3, 0.1, 0.95),
     'cajon_slap': _noise(0.12, 0.04, 0.4, 0.8),
     'cajon_tap': _noise(0.06, 0.02, 0.6, 0.7),
     'bobobo_bass': _tone(100, 50, 0.45, 0.15, 0.95),
     'bobobo_tenor': _tone(220, 150, 0.3, 0.1, 0.8),
     'bobobo_tenor2': _tone(180, 120, 0.32, 0.11, 0.85),
    }.get(piece, _noise(0.1, 0.04, 0.5, 0.6))
    _cache[piece] = v
    return v

PAN = {'hat': -0.25, 'hatopen': -0.25, 'ride': 0.3, 'ridebell': 0.3,
       'tamborim': 0.35, 'agogo': -0.35, 'agogo_hi': -0.2, 'shaker': 0.25,
       'caixa': -0.1, 'repique': 0.2, 'tom1': 0.2, 'tom2': 0.3, 'floor': 0.35}

def render(segments):
    """segments: [(label, [docs])] -> (stereo float, [(label, inicio_s)])"""
    tracks, marks, cursor = [], [], 0.3
    total = 0.3
    placed = []
    for label, docs in segments:
        marks.append((label, round(cursor, 1)))
        for doc in docs:
            bpm, meter = doc['bpm'], doc['meter']
            spb = 60.0 / bpm
            bar_dur = spb * (3 if meter == '6/8' else 4 if meter == '4/4' else 3)
            dur = bar_dur * doc['bars']
            for ev in doc['events']:
                t = cursor + (ev['time_sec'] - 0.25)
                placed.append((t, ev['piece'], ev['velocity']))
            cursor += dur
        cursor += 0.6
    total = cursor + 1.0
    buf = np.zeros((int(total * SR), 2))
    for t, piece, vel in placed:
        v = voice(piece) * (0.25 + 0.75 * vel)
        i = int(t * SR); n = min(len(v), len(buf) - i)
        if n <= 0: continue
        pan = PAN.get(piece, 0.0)
        buf[i:i+n, 0] += v[:n] * (1 - max(pan, 0) * 0.6)
        buf[i:i+n, 1] += v[:n] * (1 + min(pan, 0) * 0.6)
    peak = np.max(np.abs(buf)) or 1.0
    return buf / peak * 0.89, marks

def save(name, segments, manifest):
    buf, marks = render(segments)
    wav_path = os.path.join(OUT, name + '.wav')
    with wave.open(wav_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf * 32767).astype('<i2').tobytes())
    mp3_path = os.path.join(OUT, name + '.mp3')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav_path,
                    '-codec:a', 'libmp3lame', '-b:a', '192k', mp3_path],
                   check=True)
    manifest.append(f"\n## {name}.mp3 ({len(buf)/SR:.0f}s)")
    for label, t in marks:
        manifest.append(f"- {int(t//60)}:{int(t%60):02d} {label}")
    print(name, f"{len(buf)/SR:.0f}s")
    return mp3_path

def load(rel, base=HERE):
    return json.load(open(os.path.join(base, rel)))

index = load('index.json')
def find(genre, family, section, var=1):
    e = [x for x in index if x['genre'] == genre and x['family'] == family
         and x['section'] == section and x['variant'] == var][0]
    return load(e['json'])

def slug(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return '-'.join(s.replace('/', ' ').split())

manifest = ["# Demos da biblioteca expandida — sintese clara por peca",
            "Julgamento e do desenho/levada (timbre nao e o kit real).",
            "Cada trecho: verso + refrao da familia (variante 01)."]

# --- samba antes/depois
old_base = os.path.join(HERE, '..', 'biblioteca-antes-samba')
old_index = json.load(open(os.path.join(old_base, 'index-864.json')))
def find_old(family, section):
    e = [x for x in old_index if x['genre'] == 'Samba' and x['family'] == family
         and x['section'] == section and x['variant'] == 1][0]
    return load(e['json'], old_base)
segs = []
for fam in ('Samba de Enredo', 'Pagode'):
    segs.append((f"ANTES {fam} (verso+refrao x2)",
                 [find_old(fam, 'Verse'), find_old(fam, 'Chorus')] * 2))
for fam in ('Samba de Enredo', 'Samba Escola Leve', 'Pagode',
            'Samba Partido Alto', 'Samba de Roda', 'Samba no Kit'):
    segs.append((f"DEPOIS {fam} (verso+refrao x2)",
                 [find('Samba', fam, 'Verse'), find('Samba', fam, 'Chorus')] * 2))
save('00-samba-antes-depois', segs, manifest)

# --- um MP3 por genero (todos os 31; novos primeiro na numeracao)
genres = []
for e in index:
    if e['genre'] not in genres: genres.append(e['genre'])
new_first = [g for g in genres if g not in
             ('Rock', 'Pop', 'Worship', 'Bossa', 'Jazz', 'Funk', 'Metal',
              'Percussão', 'Samba')]
ordered = new_first + [g for g in genres if g not in new_first]
for i, genre in enumerate(ordered, 1):
    fams = []
    for e in index:
        if e['genre'] == genre and e['family'] not in fams:
            fams.append(e['family'])
    segs = [(f"{fam} — verso+refrao",
             [find(genre, fam, 'Verse'), find(genre, fam, 'Chorus')])
            for fam in fams]
    save(f"{i:02d}-{slug(genre)}", segs, manifest)

with open(os.path.join(OUT, 'MANIFEST.md'), 'w') as f:
    f.write('\n'.join(manifest) + '\n')
print('demos em', OUT)
