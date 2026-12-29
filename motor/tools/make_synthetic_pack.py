#!/usr/bin/env python3
"""Gera o pack sintético mínimo de teste (mesmo formato do pack real:
kit.json + audio/*.flac por stem + LICENSE/NOTICE/manifest.sha256).

NÃO é kit de produção nem sample de kit real: sons sintetizados aqui,
determinísticos, só p/ validar o caminho pack -> motor multi-mic enquanto
o pack-piloto do Studio Kit não existe. Requer ffmpeg p/ codificar FLAC.
Uso: python3 tools/make_synthetic_pack.py [dir_saida]
"""
import hashlib, json, math, os, struct, subprocess, sys, wave

SR = 48000
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(__file__), "..", "testdata", "synthetic-kit")
AUDIO = os.path.join(OUT, "audio")
os.makedirs(AUDIO, exist_ok=True)

class Noise:
    def __init__(self, seed): self.s = seed & 0xFFFFFFFF
    def next(self):
        self.s = (self.s * 1664525 + 1013904223) & 0xFFFFFFFF
        return (self.s / 0x80000000) - 1.0

def env_decay(n, tau):
    return [math.exp(-i / (tau * SR)) for i in range(n)]

def kick(n, seed, amp):
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        f = 45 + 85 * math.exp(-t * 55)
        phase += 2 * math.pi * f / SR
        out.append(amp * math.sin(phase) * math.exp(-t * 11) +
                   0.25 * amp * math.sin(2 * math.pi * 900 * t) * math.exp(-t * 220))
    return out

def snare(n, seed, amp, bright):
    nz, out, lp = Noise(seed), [], 0.0
    for i in range(n):
        t = i / SR
        w = nz.next()
        lp += (0.55 if bright else 0.3) * (w - lp)
        hp = w - lp
        out.append(amp * (0.75 * hp * math.exp(-t * (16 if bright else 22)) +
                          0.55 * math.sin(2 * math.pi * 191 * t) * math.exp(-t * 38)))
    return out

def tom(n, seed, amp, freq):
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        f = freq * (1 + 0.25 * math.exp(-t * 30))
        phase += 2 * math.pi * f / SR
        out.append(amp * (math.sin(phase) + 0.3 * math.sin(2 * phase)) * math.exp(-t * 7))
    return out

def hat(n, seed, amp, decay):
    nz, out, lp = Noise(seed), [], 0.0
    for i in range(n):
        t = i / SR
        w = nz.next(); lp += 0.12 * (w - lp)
        out.append(amp * (w - lp) * math.exp(-t * decay))
    return out

def crash(n, seed, amp):
    nz, out, lp = Noise(seed), [], 0.0
    for i in range(n):
        t = i / SR
        w = nz.next(); lp += 0.08 * (w - lp)
        shimmer = 0.25 * math.sin(2 * math.pi * 5230 * t) * math.exp(-t * 3)
        out.append(amp * ((w - lp) * 0.8 + shimmer) * math.exp(-t * 1.6))
    return out

def ride(n, seed, amp):
    nz, out, lp = Noise(seed), [], 0.0
    for i in range(n):
        t = i / SR
        w = nz.next(); lp += 0.1 * (w - lp)
        ping = 0.5 * math.sin(2 * math.pi * 3120 * t) * math.exp(-t * 9)
        out.append(amp * ((w - lp) * 0.35 + ping) * math.exp(-t * 2.2))
    return out

# stems derivados do close: OH = atrasado/filtrado/estéreo; room = ecos+LP.
# Mesmo nº de frames do close (alinhamento do take, contrato do formato).
def derive(close, delay_ms, gain, lp_coef, echoes=()):
    n = len(close)
    d = int(delay_ms * SR / 1000)
    src = [0.0] * d + close[:n - d] if d else list(close)
    for ems, eg in echoes:
        ed = int(ems * SR / 1000)
        for i in range(ed, n):
            src[i] += eg * close[i - ed]
    out_l, out_r, lp_l, lp_r = [], [], 0.0, 0.0
    for i, x in enumerate(src):
        lp_l += lp_coef * (x - lp_l)
        # R levemente atrasado (imagem estéreo) via amostra anterior do LP
        lp_r += lp_coef * ((src[i - 7] if i >= 7 else 0.0) - lp_r)
        out_l.append(gain * lp_l)
        out_r.append(gain * 0.92 * lp_r)
    return out_l, out_r

def write_flac(name, channels):
    """channels: lista de listas float -1..1 -> WAV 24-bit temporário -> FLAC."""
    n = len(channels[0])
    wav_path = os.path.join(AUDIO, name + ".tmp.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(len(channels)); w.setsampwidth(3); w.setframerate(SR)
        frames = bytearray()
        for i in range(n):
            for ch in channels:
                v = max(-1.0, min(1.0, ch[i]))
                iv = int(round(v * 8388607))
                frames += struct.pack("<i", iv)[:3]
        w.writeframes(bytes(frames))
    flac_path = os.path.join(AUDIO, name + ".flac")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav_path,
                    "-c:a", "flac", "-sample_fmt", "s32", flac_path], check=True)
    os.remove(wav_path)
    return "audio/" + name + ".flac"

# peça -> articulações -> camadas -> takes; cada take: close + OH + room
# (fn, segundos, amp) por take; seed varia p/ RR ser audível/identificável.
SPEC = [
    # slot, family, strip, choke, piece_id, label, diam, depth, arts
    ("kick", "kick", "kick", 0, "syn-kick-22", "Kick sintetico 22", 22, 18,
     [("hit", None, [(1, 127, [(lambda n, s: kick(n, s, 0.95), 0.7),
                                (lambda n, s: kick(n, s, 0.90), 0.7)])])]),
    ("snare", "snare", "snare", 0, "syn-snare-14", "Caixa sintetica 14x5.5", 14, 5.5,
     [("hit", None, [(1, 70, [(lambda n, s: snare(n, s, 0.45, False), 0.55),
                               (lambda n, s: snare(n, s, 0.42, False), 0.55)]),
                     (71, 127, [(lambda n, s: snare(n, s, 0.85, True), 0.55),
                                (lambda n, s: snare(n, s, 0.80, True), 0.55)])]),
      ("rimshot", None, [(1, 127, [(lambda n, s: snare(n, s, 0.95, True), 0.5)])]),
      ("sidestick", None, [(1, 127, [(lambda n, s: tom(n, s, 0.35, 820), 0.18)])])]),
    ("tom1", "tom", "tom1", 0, "syn-tom-12", "Tom sintetico 12", 12, 9,
     [("hit", None, [(1, 127, [(lambda n, s: tom(n, s, 0.8, 165), 0.8),
                                (lambda n, s: tom(n, s, 0.76, 163), 0.8)])])]),
    ("floor", "tom", "floor", 0, "syn-floor-16", "Surdo sintetico 16", 16, 16,
     [("hit", None, [(1, 127, [(lambda n, s: tom(n, s, 0.85, 98), 1.0),
                                (lambda n, s: tom(n, s, 0.81, 97), 1.0)])])]),
    ("hihat", "hihat", "hihat", 1, "syn-hat-14", "Chimbal sintetico 14", 14, None,
     [("closed", 0.0, [(1, 127, [(lambda n, s: hat(n, s, 0.5, 90), 0.35),
                                  (lambda n, s: hat(n, s, 0.47, 95), 0.35)])]),
      ("half", 0.5, [(1, 127, [(lambda n, s: hat(n, s, 0.55, 14), 0.8),
                                (lambda n, s: hat(n, s, 0.52, 15), 0.8)])]),
      ("open", 1.0, [(1, 127, [(lambda n, s: hat(n, s, 0.6, 4.5), 1.6),
                                (lambda n, s: hat(n, s, 0.57, 4.8), 1.6)])]),
      ("pedal", None, [(1, 127, [(lambda n, s: hat(n, s, 0.45, 160), 0.22)])])]),
    ("crash1", "cymbal", "crash1", 2, "syn-crash-16", "Crash sintetico 16", 16, None,
     [("hit", None, [(1, 127, [(lambda n, s: crash(n, s, 0.7), 2.2),
                                (lambda n, s: crash(n, s, 0.66), 2.2)])])]),
    ("ride", "cymbal", "ride", 0, "syn-ride-20", "Ride sintetico 20", 20, None,
     [("hit", None, [(1, 127, [(lambda n, s: ride(n, s, 0.55), 1.6),
                                (lambda n, s: ride(n, s, 0.52), 1.6)])]),
      ("bell", None, [(1, 127, [(lambda n, s: tom(n, s, 0.5, 1240), 0.9)])])]),
]

pieces, slots, seed = [], [], 1000
for slot_id, family, strip, choke, pid, label, diam, depth, arts in SPEC:
    slots.append({"id": slot_id, "family": family, "strip": strip,
                  "chokeGroup": choke, "piece": pid})
    piece = {"id": pid, "family": family, "label": label, "finishId": "synthetic",
             "gainDb": 0.0, "tuneSemitones": 0.0, "articulations": []}
    if diam: piece["diameterIn"] = diam
    if depth: piece["depthIn"] = depth
    for art_id, openness, layers in arts:
        art = {"id": art_id, "layers": []}
        if openness is not None: art["openness"] = openness
        for vel_min, vel_max, takes in layers:
            layer = {"velMin": vel_min, "velMax": vel_max, "takes": []}
            for ti, (fn, seconds) in enumerate(takes):
                seed += 17
                n = int(seconds * SR)
                close = fn(n, seed)
                oh_l, oh_r = derive(close, 1.2, 0.55, 0.45)
                room_l, room_r = derive(close, 9.0, 0.5, 0.16,
                                        echoes=[(37, 0.35), (83, 0.22), (149, 0.12)])
                base = f"{pid}-{art_id}-v{vel_min}-t{ti}"
                stems = [
                    {"kind": "close", "file": write_flac(base + "-close", [close]),
                     "gainDb": 0.0},
                    {"kind": "overhead", "file": write_flac(base + "-oh", [oh_l, oh_r]),
                     "gainDb": -3.0},
                    {"kind": "room", "file": write_flac(base + "-room", [room_l, room_r]),
                     "gainDb": -6.0},
                ]
                layer["takes"].append({"stems": stems})
            art["layers"].append(layer)
        piece["articulations"].append(art)
    pieces.append(piece)

kit = {"schemaVersion": 1, "id": "synthetic-test-kit",
       "name": "Kit sintetico de teste (nao e kit real)",
       "license": "CC0-1.0",
       "attribution": "Sons sintetizados por tools/make_synthetic_pack.py",
       "slots": slots, "pieces": pieces}
with open(os.path.join(OUT, "kit.json"), "w") as f:
    json.dump(kit, f, indent=1)
with open(os.path.join(OUT, "LICENSE.txt"), "w") as f:
    f.write("CC0-1.0 — sons sinteticos gerados para teste do motor.\n")
with open(os.path.join(OUT, "NOTICE.txt"), "w") as f:
    f.write("Pack sintetico de teste; nao usar como kit de producao.\n")

lines = []
for root, _, files in os.walk(OUT):
    for name in sorted(files):
        if name == "manifest.sha256": continue
        path = os.path.join(root, name)
        rel = os.path.relpath(path, OUT)
        lines.append(f"{hashlib.sha256(open(path,'rb').read()).hexdigest()}  {rel}")
with open(os.path.join(OUT, "manifest.sha256"), "w") as f:
    f.write("\n".join(sorted(lines)) + "\n")
print(f"pack sintetico em {OUT}: {len(lines)} arquivos")

# FLACs de valores conhecidos (teste sample-exato do decodificador)
def known(name, channels, sampwidth):
    wav_path = os.path.join(OUT, "..", name + ".tmp.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(len(channels)); w.setsampwidth(sampwidth); w.setframerate(SR)
        frames = bytearray()
        for i in range(len(channels[0])):
            for ch in channels:
                if sampwidth == 3:
                    frames += struct.pack("<i", ch[i])[:3]
                else:
                    frames += struct.pack("<h", ch[i])
        w.writeframes(bytes(frames))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav_path, "-c:a", "flac",
                    os.path.join(OUT, "..", name + ".flac")], check=True)
    os.remove(wav_path)

known("flac-known-mono24", [[((i * 1234567) % 2000001) - 1000000 for i in range(10000)]], 3)
known("flac-known-stereo16",
      [[int(20000 * math.sin(i * 0.05)) for i in range(8000)],
       [int(-15000 * math.cos(i * 0.031)) + (30000 if i == 4000 else 0) for i in range(8000)]], 2)
