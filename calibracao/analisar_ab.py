#!/usr/bin/env python3
"""Mede antes/depois: pico, true-peak aprox (4x), RMS, crest por trecho."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
def load(f):
    sr,a=wavfile.read(f); return sr,a.astype(np.float64)
def stats(a,sr,t0,t1,label):
    x=a[int(t0*sr):int(t1*sr)]
    pk=np.abs(x).max(); rms=np.sqrt((x**2).mean())
    up=resample_poly(x,4,1,axis=0); tp=np.abs(up).max()
    db=lambda v:20*np.log10(max(v,1e-12))
    print(f"{label:28s} pico {db(pk):6.2f} dBFS  true-peak~ {db(tp):6.2f} dBTP  RMS {db(rms):6.2f}  crest {db(pk/rms):5.2f} dB")
    return db(pk),db(tp),db(rms)
for name in ('antes','depois'):
    sr,a=load(f'/tmp/opendrums-calib/{name}.wav')
    print(f"== {name} ({len(a)/sr:.0f}s @{sr})")
    stats(a,sr,0,21,'groove rock estrada')
    stats(a,sr,24,33,'pior caso vel127 x3')
    stats(a,sr,36,74,'sweep velocity')
    # sweep por golpe: janelas de 0.7s a partir de 36.5, 3 pecas x 15 vel
    vels=[10,20,31,32,47,48,63,64,79,80,95,96,111,112,127]
    for pi,piece in enumerate(['snare','kick','hihat']):
        base=36.5+pi*(15*0.7+0.7); peaks=[]
        for i,v in enumerate(vels):
            x=a[int((base+i*0.7)*sr):int((base+i*0.7+0.6)*sr)]
            peaks.append(20*np.log10(np.abs(x).max()))
        print(f" sweep {piece}: "+" ".join(f"{v}:{p:.1f}" for v,p in zip(vels,peaks)))
