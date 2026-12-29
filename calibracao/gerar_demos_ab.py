#!/usr/bin/env python3
"""Corta o render A/B em demos WAV 24-bit p/ Gabriel julgar de ouvido.
antes: trim p/ pico -1 dBFS (sem trim clipa: +0,64 dBFS no groove).
depois: como calibrado, sem trim. depois-levelmatch: RMS igual ao antes
com trim, p/ julgar equilíbrio sem viés de volume."""
import os, wave
import numpy as np
from scipy.io import wavfile
ROOT = os.path.expanduser('~/workspace/opendrums')
OUT = f'{ROOT}/demos/calibracao-ganhos'
os.makedirs(OUT, exist_ok=True)

def write24(path, sr, a):
    pcm = np.clip(np.round(a * (2**23 - 1)), -2**23, 2**23 - 1).astype(np.int32)
    b = np.empty((len(pcm), 2, 3), dtype=np.uint8)
    v = pcm & 0xFFFFFF
    b[:, :, 0] = v & 0xFF; b[:, :, 1] = (v >> 8) & 0xFF; b[:, :, 2] = (v >> 16) & 0xFF
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr)
    w.writeframes(b.tobytes()); w.close()
    pk = 20*np.log10(np.abs(a).max()); rms = 20*np.log10(np.sqrt((a**2).mean()))
    print(f'{os.path.basename(path)}: pico {pk:.2f} dBFS RMS {rms:.2f} dBFS {len(a)/sr:.1f}s')

sr, antes = wavfile.read('/tmp/opendrums-calib/antes.wav'); antes = antes.astype(np.float64)
_, depois = wavfile.read('/tmp/opendrums-calib/depois.wav'); depois = depois.astype(np.float64)
g = slice(0, int(21*sr))
trim = 10**(-1/20) / np.abs(antes[g]).max()
print(f'trim do antes: {20*np.log10(trim):.2f} dB')
write24(f'{OUT}/01-rock-estrada-ANTES-trim-1dB.wav', sr, antes[g]*trim)
write24(f'{OUT}/02-rock-estrada-DEPOIS-calibrado.wav', sr, depois[g])
rms_a = np.sqrt(((antes[g]*trim)**2).mean()); rms_d = np.sqrt((depois[g]**2).mean())
write24(f'{OUT}/03-rock-estrada-DEPOIS-levelmatch.wav', sr, depois[g]*(rms_a/rms_d))
s = slice(int(36*sr), int(74*sr))
write24(f'{OUT}/04-sweep-velocity-DEPOIS.wav', sr, depois[s])
w_ = slice(int(24*sr), int(33*sr))
write24(f'{OUT}/05-pior-caso-vel127-DEPOIS.wav', sr, depois[w_])
