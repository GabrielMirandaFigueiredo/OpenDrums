#!/usr/bin/env python3
"""Subset do pack p/ medição/render rápido: symlinks + kit.json filtrado.
Uso: subset_pack.py <pack> <saida> <modo>
  medir  = camada do topo (todos os takes) de toda articulação +
           todas as camadas (1 take) das articulações principais
  groove = só peças/articulações/camadas/takes que a levada usa (ver render_ab.py)
"""
import json, os, sys, shutil
MAIN = {('kick','hit'),('kick','hit-contact'),('snare','hit'),('hihat','closed'),
        ('hihat','open'),('ride','hit'),('crash1','hit'),('tom1','hit'),('floor2','hit')}
def build(pack, out, keep):
    kit = json.load(open(os.path.join(pack,'kit.json')))
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(os.path.join(out,'audio'))
    for piece in kit['pieces']:
        for art in piece['articulations']:
            layers=[]
            for li,layer in enumerate(art['layers']):
                takes=[]
                for ti,take in enumerate(layer['takes']):
                    if not keep(piece['id'],art['id'],li,len(art['layers']),ti): continue
                    for s in take['stems']:
                        dst=os.path.join(out,s['file'])
                        if not os.path.exists(dst):
                            os.symlink(os.path.abspath(os.path.join(pack,s['file'])),dst)
                    takes.append(take)
                if takes: layers.append({**layer,'takes':takes})
            art['layers']=layers
    json.dump(kit,open(os.path.join(out,'kit.json'),'w'),ensure_ascii=False,indent=1)
    for f in ('LICENSE.txt','NOTICE.txt'):
        src=os.path.join(pack,f)
        if os.path.exists(src): shutil.copy(src,out)
    n=sum(len(a['layers']) for p in kit['pieces'] for a in p['articulations'])
    print(out,'camadas',n)
USED = {('kick','hit'),('snare','hit'),('snare','rimshot'),('snare','sidestick'),
        ('hihat','closed'),('hihat','open'),('hihat','pedal'),('ride','hit'),
        ('ride','bell'),('crash1','hit'),('crash2','hit'),('tom1','hit'),
        ('floor1','hit'),('floor2','hit')}
if __name__=='__main__':
    pack,out,mode=sys.argv[1],sys.argv[2],sys.argv[3]
    if mode=='medir':
        build(pack,out,lambda p,a,li,nl,ti: li==nl-1 or ((p,a) in MAIN and ti==0))
    elif mode=='groove':
        build(pack,out,lambda p,a,li,nl,ti: (p,a) in USED or (li==nl-1 and ti==0))
