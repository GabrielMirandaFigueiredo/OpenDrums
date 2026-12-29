#!/usr/bin/env python3
"""OpenDrums humanize v2 (28/12/2026).

Nao altera o desenho das levadas de build_grooves.py; so a performance:
dinamica por secao/posicao metrica/mao, microtiming por peca e estilo,
ruido correlacionado AR(1) por peca + energia global por compasso,
acoplamento velocity<->timing, crescendo de virada, alternancia de maos/pes.
Render com camadas de velocity e round-robins REAIS do DRSKit (CC-BY 4.0,
fontes/drskit-sfz) e Gogodze Phu Vol I (CC0, /tmp/gogodze/vol1).
Deterministico por seed (estilo+nome+'humanize-v2').
"""
import json, math, os, random, re, struct, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_grooves import GROOVES, STEPS, VEL, GM, SLUG, slug, GAIN, SR

ROOT = os.path.expanduser('~/workspace/opendrums')
SAMPLES = os.path.join(ROOT, 'fontes/drskit-sfz/DrumGizmo/DRSKit/Samples')
REGION = os.path.join(ROOT, 'fontes/drskit-sfz/DrumGizmo/DRSKit/Data/region')
MACRO = os.path.join(ROOT, 'fontes/drskit-sfz/DrumGizmo/DRSKit/Data/macro.txt')
CACHE = '/tmp/opendrums-humanize/wav'
GOG = '/tmp/gogodze/vol1'

# peca -> (articulacao DRSKit, [(mic, ganho, pan)])
ART = {
 'kick':    ('Kdrum_without_contact', [('Kdrum_front',1.0,0),('Kdrum_back',0.7,0),('OHL',0.35,-0.6),('OHR',0.35,0.6)]),
 'snare':   ('Snare',      [('Snare_top',1.0,-0.15),('Snare_bottom',0.55,-0.15),('OHL',0.4,-0.6),('OHR',0.4,0.6)]),
 'rim':     ('Snare_rim',  [('Snare_top',1.0,-0.15),('Snare_bottom',0.4,-0.15),('OHL',0.4,-0.6),('OHR',0.4,0.6)]),
 'hat':     ('Hihat_closed',[('Hihat',1.0,-0.45),('OHL',0.4,-0.7),('OHR',0.3,0.7)]),
 'hatopen': ('Hihat_open', [('Hihat',1.0,-0.45),('OHL',0.4,-0.7),('OHR',0.3,0.7)]),
 'hatfoot': ('Hihat_foot', [('Hihat',1.0,-0.45),('OHL',0.35,-0.7),('OHR',0.25,0.7)]),
 'ride':    ('Ride_tip',  [('Ride',1.0,0.45),('OHL',0.35,-0.7),('OHR',0.45,0.7)]),
 'ridebell':('Ride_tip_bell',[('Ride',1.0,0.45),('OHL',0.35,-0.7),('OHR',0.45,0.7)]),
 'crash':   ('Crash_left_shank',[('OHL',1.0,-0.55),('OHR',0.8,0.55)]),
 'tom1':    ('Tom1', [('Tom1',1.0,-0.25),('OHL',0.35,-0.6),('OHR',0.35,0.6)]),
 'tom2':    ('Tom2', [('Tom2',1.0,0.05),('OHL',0.35,-0.6),('OHR',0.35,0.6)]),
 'floor':   ('Tom3', [('Tom3',1.0,0.35),('OHL',0.35,-0.6),('OHR',0.35,0.6)]),
}
# derivadas (sem sample proprio no kit): base, pitch ratio, trunc seg, ganho extra
DERIVED = {
 'clap':    ('snare', 1.0, 0.22, 0.9),
 'surdo1':  ('floor', 0.82, None, 1.1),
 'surdo2':  ('floor', 0.74, None, 0.95),
 'tamborim':('rim', 1.35, 0.12, 0.8),
 'shaker':  ('hat', 1.0, 0.07, 0.55),
 'agogo':   ('ride', 1.5, 0.28, 0.7),
 'caixa':   ('snare', 1.0, None, 1.0),
 'repique': ('tom1', 1.18, None, 1.0),
}

def macro_ranges():
    txt = open(MACRO).read()
    return {m.group(1): int(m.group(2)) for m in re.finditer(r'#define \$(\w+) (\d+)', txt)}

def layers_of(artic, macros):
    """[(lovel, hivel, [takes])] a partir do region .txt do SFZ."""
    txt = open(os.path.join(REGION, artic + '.txt')).read()
    groups = {}
    for m in re.finditer(r'lovel=\$(\w+) hivel=\$(\w+).*?region_label=(\d+)', txt):
        lo, hi, take = macros[m.group(1)], macros[m.group(2)], int(m.group(3))
        groups.setdefault((lo, hi), []).append(take)
    return sorted((lo, hi, sorted(t)) for (lo, hi), t in groups.items())

def pick_rr(takes, k=3):
    if len(takes) <= k: return takes
    idx = [round(i*(len(takes)-1)/(k-1)) for i in range(k)]
    return [takes[i] for i in idx]

def decode_needed():
    """Decodifica (sandbox) os FLAC selecionados: ate 3 RR por camada."""
    macros = macro_ranges()
    plan, cmds = {}, []
    os.makedirs(CACHE, exist_ok=True)
    for piece, (artic, mics) in ART.items():
        lays = []
        for lo, hi, takes in layers_of(artic, macros):
            chosen = pick_rr(takes)
            lays.append((lo, hi, chosen))
            for take in chosen:
                for mic, g, pan in mics:
                    src = os.path.join(SAMPLES, artic, f'{take}-{artic}-{mic}.flac')
                    dst = os.path.join(CACHE, f'{artic}_{take}_{mic}.wav')
                    if not os.path.exists(dst):
                        cmds.append(f'ffmpeg -v error -y -i "{src}" -ar {SR} -ac 1 "{dst}"')
        plan[piece] = lays
    if cmds:
        script = '/tmp/opendrums-humanize/decode.sh'
        os.makedirs(os.path.dirname(script), exist_ok=True)
        open(script, 'w').write('\n'.join(cmds) + '\n')
        print(f'decodificando {len(cmds)} FLACs em sandbox...')
        subprocess.run(['/opt/hatch/bin/run-sandboxed', '--input', SAMPLES,
                        '--input', script, '--output', CACHE + '/',
                        '--', 'bash', script], check=True)
    return plan

def load_wav(path):
    w = wave.open(path); n, fr, ch = w.getnframes(), w.getframerate(), w.getnchannels()
    raw = w.readframes(n); w.close()
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if ch == 2: a = a.reshape(-1, 2).mean(1)
    if fr != SR:
        idx = np.linspace(0, len(a)-1, int(len(a)*SR/fr))
        a = np.interp(idx, np.arange(len(a)), a)
    return a

_sample_cache = {}
def piece_audio(piece, plan, vel127, rr_index):
    """Audio estereo da peca na camada de velocity real + round-robin."""
    base = DERIVED[piece][0] if piece in DERIVED else piece
    artic, mics = ART[base]
    lays = plan[base]
    lo, hi, takes = next((l for l in lays if l[0] <= vel127 <= l[1]), lays[-1])
    take = random.Random(base+str(rr_index)).choice(takes)
    key = (base, take)
    if key not in _sample_cache:
        parts = []
        for mic, g, pan in mics:
            a = load_wav(os.path.join(CACHE, f'{artic}_{take}_{mic}.wav')) * g
            parts.append((a, pan))
        L = max(len(a) for a, _ in parts)
        out = np.zeros((L, 2))
        for a, pan in parts:
            out[:len(a), 0] += a * math.sqrt(1-pan)
            out[:len(a), 1] += a * math.sqrt(1+pan)
        _sample_cache[key] = out
    return _sample_cache[key]

def gog_audio(piece, vel, rr_index):
    """Cajon/bobobo reais: 3 camadas (vl1-3) x 3 RR."""
    vl = 1 if vel < 0.45 else 2 if vel < 0.78 else 3
    rr = random.Random(piece+str(rr_index)).randint(1,3)
    name = {'cajon_bass': f'cajon_sl1_vl{vl}_rr{rr}_dyn.wav',
            'cajon_slap': f'cajon_sl3_vl{vl}_rr{rr}_dyn.wav',
            'cajon_tap':  f'cajon_sl5_vl{vl}_rr{rr}_dyn.wav',
            'bobobo_bass': f'bobobo_bass_vl{vl}_rr{rr}.wav',
            'bobobo_tenor': f'bobobo_tenor_l_vl{vl}_rr{rr}.wav',
            'bobobo_tenor2': f'bobobo_tenor_s_vl{vl}_rr{rr}.wav'}[piece]
    if name not in _sample_cache:
        a = load_wav(os.path.join(GOG, name))
        pk = np.abs(a).max() or 1
        pan = {'cajon_bass':0,'cajon_slap':-0.1,'cajon_tap':0.15,
               'bobobo_bass':-0.2,'bobobo_tenor':0.25,'bobobo_tenor2':0.45}[piece]
        gain = {'cajon_bass':0.95,'cajon_slap':0.85,'cajon_tap':0.5,
                'bobobo_bass':0.95,'bobobo_tenor':0.85,'bobobo_tenor2':0.85}[piece]
        a = a / pk * gain
        _sample_cache[name] = np.stack([a*math.sqrt(1-pan), a*math.sqrt(1+pan)], 1)
    return _sample_cache[name]

# ---------------- parametros por estilo ----------------
# dyn: intensidade da variacao dinamica; tim: escala do microtiming;
# snare_back: laid-back do backbeat (ms); kick_push: bumbo (ms, neg=adiantado);
# ghost: escala das ghost notes; hat_accent: contraste acento/contratempo do chimbal
STYLE = {
 'Rock':      dict(dyn=1.0, tim=1.0, snare_back=9,  kick_push=-2, ghost=0.85, hat_accent=0.30),
 'Pop':       dict(dyn=0.8, tim=0.7, snare_back=3,  kick_push=-1, ghost=0.9,  hat_accent=0.22),
 'Worship':   dict(dyn=1.1, tim=1.0, snare_back=11, kick_push=-2, ghost=0.8,  hat_accent=0.26),
 'Bossa Nova':dict(dyn=1.0, tim=0.9, snare_back=4,  kick_push=-4, ghost=0.7,  hat_accent=0.20),
 'Samba':     dict(dyn=1.1, tim=1.0, snare_back=2,  kick_push=0,  ghost=0.75, hat_accent=0.30),
 'Jazz':      dict(dyn=1.2, tim=1.1, snare_back=6,  kick_push=0,  ghost=0.7,  hat_accent=0.34),
 'Funk':      dict(dyn=1.2, tim=0.9, snare_back=5,  kick_push=-3, ghost=0.65, hat_accent=0.42),
 'Metal':     dict(dyn=0.7, tim=0.45,snare_back=-1, kick_push=-1, ghost=0.9,  hat_accent=0.18),
 'Percussão': dict(dyn=1.1, tim=1.0, snare_back=6,  kick_push=-2, ghost=0.75, hat_accent=0.30),
}
SECTION_DYN = {'intro': 0.80, 'verse': 0.88, 'chorus': 0.94, 'fill': 0.90, 'resolve': 0.95}
# perfil de semicolcheias do samba (ms): 2a atrasada, 3a/4a adiantadas (balanço)
SAMBA_PROFILE = [0, 7, -9, -14]

class AR:
    """Ruido correlacionado: memoria entre golpes (nao e ruido branco)."""
    def __init__(self, rng, rho=0.65, sigma=1.0):
        self.rng, self.rho, self.sigma, self.x = rng, rho, sigma, 0.0
    def next(self):
        self.x = self.rho*self.x + math.sqrt(1-self.rho**2)*self.rng.gauss(0, self.sigma)
        return self.x

def build_events(gr):
    steps = STEPS[gr['meter']]
    spb = 60.0/gr['bpm']
    step_dur = spb/4 if gr['meter'] in ('4/4', '3/4') else spb/3
    P = STYLE[gr['style']]
    rng = random.Random(gr['style'] + gr['name'] + 'humanize-v2')
    seq = [('intro', gr['sections']['intro']), ('verse', gr['sections']['verse']),
           ('chorus', gr['sections']['chorus']), ('fill', gr['sections']['fill'])]
    resolve = dict(gr['sections']['verse'][0])
    if gr['style'] in ('Rock','Pop','Worship','Funk','Metal','Samba'):
        resolve = dict(resolve); resolve['crash'] = 'X' + '.'*(steps-1)
    seq.append(('resolve', [resolve]))

    # energia global por compasso (frase respira: 2o compasso empurra)
    total_bars = sum(len(b) for _, b in seq)
    bar_energy, e_ar = [], AR(rng, rho=0.55, sigma=0.06)
    for i in range(total_bars):
        bar_energy.append(1.0 + e_ar.next() + (0.02 if i % 2 == 1 else 0.0))
    vel_ar, tim_ar = {}, {}
    def ar(store, piece, rho, sigma):
        if piece not in store: store[piece] = AR(rng, rho, sigma)
        return store[piece].next()
    # offset de tempo compartilhado por posicao (pecas juntas andam juntas)
    pos_offset = {}
    hit_count = {}
    events, bar_no, t0 = [], 0, 0.25
    sec_ranges = {}
    for sec, bars in seq:
        start = bar_no
        for bar_idx, bar in enumerate(bars):
            for piece, grid in bar.items():
                for i, ch in enumerate(grid):
                    if ch == '.': continue
                    base = VEL[ch]
                    beat = i % 4 == 0
                    eighth = i % 2 == 0
                    # ---- dinamica ----
                    vel = base * SECTION_DYN[sec] * bar_energy[bar_no]
                    if sec == 'fill':  # crescendo + empurrao ate a resolucao
                        vel *= 0.88 + 0.30 * (i / max(steps-1, 1))
                    if ch == 'g':
                        vel *= P['ghost']
                    if piece in ('hat', 'hatopen', 'ride', 'shaker', 'caixa', 'tamborim'):
                        # mao dominante acentua tempos, contratempo respira
                        if beat: vel *= 1 + P['hat_accent']*0.5
                        elif eighth: vel *= 1 - P['hat_accent']*0.35
                        else: vel *= 1 - P['hat_accent']*0.8
                    if piece in ('kick', 'surdo1', 'surdo2', 'cajon_bass', 'bobobo_bass'):
                        vel *= 1.05 if beat else 0.92  # antecipacao mais leve
                    if piece in ('snare', 'caixa', 'cajon_slap') and beat and ch == 'X':
                        vel *= 1.04
                    # alternancia de maos/pes em sequencias rapidas
                    n = hit_count.get(piece, 0); hit_count[piece] = n + 1
                    if piece in ('kick',) and gr['style'] == 'Metal':
                        vel *= 1.0 if n % 2 == 0 else 0.93  # pe fraco do pedal duplo
                    if sec == 'fill' and piece in ('snare','tom1','tom2','floor','caixa'):
                        vel *= 1.0 if n % 2 == 0 else 0.94  # mao nao-dominante
                    vel *= 1 + ar(vel_ar, piece, 0.65, 0.09) * P['dyn']
                    if vel > 0.85: vel = 0.85 + 0.13*(1-math.exp(-(vel-0.85)/0.13))  # teto suave
                    vel = max(0.05, min(vel, 0.98))
                    # ---- microtiming ----
                    t = t0 + (bar_no*steps + i) * step_dur
                    if gr['swing'] and i % 4 == 2:
                        t += gr['swing'] * step_dur  # semicolcheia swingada atrasa
                    off = 0.0
                    if piece in ('snare', 'cajon_slap') and beat and ch == 'X':
                        off += P['snare_back']          # backbeat laid-back
                    elif piece in ('snare', 'caixa') and ch == 'g':
                        off -= 3                        # ghost colada/adiantada
                    if piece in ('kick', 'cajon_bass', 'bobobo_bass'):
                        off += P['kick_push'] if beat else P['kick_push'] - 3
                    if piece in ('hat', 'hatopen') and gr['style'] in ('Funk', 'Pop'):
                        off -= 3                        # chimbal empurrando
                    if piece == 'ride' and gr['style'] == 'Jazz':
                        off += 4 if beat else 0         # ride assentado, skip leve
                    if gr['style'] == 'Samba' and piece in ('caixa','tamborim','shaker','agogo'):
                        off += SAMBA_PROFILE[i % 4] * (100.0/gr['bpm'])
                        if piece == 'tamborim': off -= 5
                    if gr['style'] == 'Bossa Nova' and piece == 'kick' and not beat:
                        off -= 6                        # bumbo-surdo antecipa
                    if sec == 'fill':
                        off -= 6 * (i / max(steps-1, 1))  # virada empurra p/ frente
                    # acoplamento: golpe forte chega um fio antes, fraco depois
                    off += (0.75 - vel) * 6
                    off *= P['tim']
                    key = (bar_no, i)
                    if key not in pos_offset:
                        pos_offset[key] = rng.gauss(0, 2.2) * P['tim'] * (0.4 if beat else 1.0)
                    off = pos_offset[key] + max(-11.0, min(11.0, off))  # sem flam entre pecas juntas
                    off += ar(tim_ar, piece, 0.6, 2.6) * P['tim'] * (0.45 if beat else 1.0)
                    t += off / 1000.0
                    events.append(dict(section=sec, bar=bar_no+1, step=i, piece=piece,
                        midi_note=GM[piece], velocity=round(vel, 3),
                        time_sec=round(t, 4), timing_offset_ms=round(off, 2),
                        rr=n))
            bar_no += 1
        sec_ranges[sec] = [start+1, bar_no]
    events.sort(key=lambda e: e['time_sec'])
    dur = t0 + bar_no*steps*step_dur + 2.5
    return events, sec_ranges, dur, step_dur

def write_midi(path, gr, events, step_dur):
    ppq = 480
    msgs = []
    us = int(60_000_000/(gr['bpm']*1.5 if gr['meter'] == '6/8' else gr['bpm']))
    msgs.append((0, b'\xff\x51\x03' + us.to_bytes(3, 'big')))
    num, den = map(int, gr['meter'].split('/'))
    msgs.append((0, bytes([0xff, 0x58, 4, num, int(math.log2(den)), 24, 8])))
    for e in events:
        tick = int(round((e['time_sec'] - 0.25) / step_dur * (ppq//4 if gr['meter'] != '6/8' else ppq//2)))
        v = max(1, min(127, int(e['velocity']*127)))
        msgs.append((max(tick, 0), bytes([0x99, e['midi_note'], v])))
        msgs.append((max(tick, 0) + 60, bytes([0x89, e['midi_note'], 0])))
    msgs.sort(key=lambda m: m[0])
    def vlq(n):
        b = [n & 0x7f]; n >>= 7
        while n: b.append((n & 0x7f) | 0x80); n >>= 7
        return bytes(reversed(b))
    track, last = b'', 0
    for tick, data in msgs:
        track += vlq(tick-last) + data; last = tick
    track += vlq(0) + b'\xff\x2f\x00'
    with open(path, 'wb') as f:
        f.write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, ppq))
        f.write(b'MTrk' + struct.pack('>I', len(track)) + track)

def darken(a, vel):
    """Ghost soa mais escuro: mistura com media movel curta conforme velocity."""
    if vel >= 0.6: return a
    k = 2 if vel >= 0.35 else 4
    ker = np.ones(k)/k
    sm = np.stack([np.convolve(a[:, c], ker, mode='same') for c in (0, 1)], 1)
    mix = 0.55 if vel < 0.35 else 0.35
    return a*(1-mix) + sm*mix

def render(events, dur, plan):
    out = np.zeros((int(dur*SR), 2))
    hat_times = [e['time_sec'] for e in events if e['piece'] in ('hat', 'hatfoot')]
    for e in events:
        piece, vel = e['piece'], e['velocity']
        if piece.startswith(('cajon', 'bobobo')):
            s = gog_audio(piece, vel, e['rr']); extra = 1.0
        else:
            s = piece_audio(piece, plan, max(1, int(vel*127)), e['rr'])
            extra = DERIVED[piece][3] if piece in DERIVED else 1.0
            if piece in DERIVED:
                _, ratio, trunc, _ = DERIVED[piece]
                if ratio != 1.0:
                    idx = np.arange(0, len(s), ratio)
                    s = np.stack([np.interp(idx, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1)
                if trunc:
                    n = int(trunc*SR); s = s[:n].copy()
                    f = int(0.03*SR)
                    if len(s) > f: s[-f:] *= np.linspace(1, 0, f)[:, None]
        s = darken(s, vel)
        # camada real ja carrega a dinamica; ganho residual suave por golpe
        g = GAIN.get(piece, 0.9) * extra * (0.62 + 0.38*vel) * random.Random(piece+'g'+str(e['rr'])).uniform(0.97,1.03)
        i = int(e['time_sec']*SR)
        n = min(len(s), len(out)-i)
        if piece == 'hatopen':  # choke: proximo chimbal/pe fecha o aberto
            nxt = [t for t in hat_times if t > e['time_sec'] + 0.01]
            if nxt:
                n = min(n, int((nxt[0]-e['time_sec'])*SR))
                s = s[:n].copy(); f = min(int(0.04*SR), n)
                if f > 0: s[-f:] *= np.linspace(1, 0, f)[:, None]
        if n > 0: out[i:i+n] += s[:n] * g
    pk = np.abs(out).max()
    if pk > 0: out *= 10**(-1/20)/pk
    return out

def write_wav(path, a):
    pcm = (np.clip(a, -1, 1)*32767).astype(np.int16)
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes()); w.close()

if __name__ == '__main__':
    plan = decode_needed()
    print('camadas por peca:', {p: len(l) for p, l in plan.items()})
    gdir = os.path.join(ROOT, 'grooves/humanizados')
    ddir = os.path.join(ROOT, 'demos/grooves-humanizados')
    os.makedirs(gdir, exist_ok=True); os.makedirs(ddir, exist_ok=True)
    combined, stats = [], []
    for n, gr in enumerate(GROOVES, 1):
        events, ranges, dur, sd = build_events(gr)
        base = f"{n:02d}-{SLUG[gr['style']]}-{slug(gr['name']).removeprefix(SLUG[gr['style']]+'-').removeprefix('bossa-')}"
        doc = dict(name=gr['name'], style=gr['style'], bpm=gr['bpm'], meter=gr['meter'],
                   swing=gr['swing'], humanize='v2', style_params=STYLE[gr['style']],
                   note=gr['note'], sections=ranges,
                   section_order=['intro','verse','chorus','fill','resolve'], events=events)
        json.dump(doc, open(os.path.join(gdir, base+'.json'), 'w'), ensure_ascii=False, indent=1)
        write_midi(os.path.join(gdir, base+'.mid'), gr, events, sd)
        audio = render(events, dur, plan)
        write_wav(os.path.join(ddir, base+'.wav'), audio)
        combined.append(audio); combined.append(np.zeros((SR, 2)))
        vels = [e['velocity'] for e in events]
        offs = [e['timing_offset_ms'] for e in events]
        stats.append(dict(file=base, style=gr['style'], name=gr['name'], bpm=gr['bpm'],
            seconds=round(dur, 1), events=len(events),
            vel_min=round(min(vels),2), vel_max=round(max(vels),2),
            vel_std=round(float(np.std(vels)),3),
            off_std_ms=round(float(np.std(offs)),1),
            off_min_ms=round(min(offs),1), off_max_ms=round(max(offs),1)))
        print(base, 'vel std', stats[-1]['vel_std'], 'off std', stats[-1]['off_std_ms'], 'ms')
    write_wav(os.path.join(ddir, '00-todos-os-grooves-humanizados.wav'), np.concatenate(combined))
    json.dump(stats, open(os.path.join(ddir, 'stats.json'), 'w'), ensure_ascii=False, indent=1)
    print('total', len(stats), 'grooves humanizados')
