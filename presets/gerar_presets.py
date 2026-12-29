#!/usr/bin/env python3
"""Gera presets de fabrica OpenDrums (PROPOSTA 6/kit, nao aprovada por Gabriel).
Deterministico, sem samples: valores de desenho p/ calibrar apos conversao.
Portao futuro: render medido true-peak <= -1.0 dBTP antes de incluir."""
import json, math, os, re, unicodedata, copy
ROOT=os.path.dirname(os.path.abspath(__file__))
SLOTS=["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","splash","china","cowbell","tambourine"]
PAN={"kick":0,"snare":0,"tom1":-.25,"tom2":.05,"tom3":.3,"floor":.45,"hihat":-.35,"crash1":-.55,"crash2":.55,"ride":.4,"splash":-.15,"china":.65,"cowbell":.2,"tambourine":-.45}
# kit: nome, fonte, slots presentes, mics (close,oh,room), extras, nota coerencia
KITS={
 "studio":("Studio Kit","DRSKit",["kick","snare","tom1","tom3","floor","hihat","crash1","crash2","ride"],(1,1,1),["kickFront","snareBottom"],"1 rack + 2 surdos: tom2 ausente, tom3/floor = surdos"),
 "arena":("Arena Kit","MuldjordKit",["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","china"],(1,1,1),["kick2","ride2","snareBottom"],"2 bumbos/2 rides alternaveis; trigger fora"),
 "rusty":("Rusty Kit","Big Rusty Drums",["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","china"],(1,1,0),["stack","sizzleRide","sizzleCrash"],"close+OH, sem room; baqueta/vassourinha/maco; crash2=sizzle/stack trocavel"),
 "unruly":("Unruly Kit","Unruly Drums",["kick","snare","tom1","floor","hihat","crash1","ride","cowbell"],(1,1,0),["woodblock"],"sem tons: tom1=caixa13 esteira off, floor=caixa22 esteira off; cowbell slot=woodblock"),
 "jazz":("Jazz Kit","Virtuosity Drums",["kick","snare","tom1","floor","hihat","crash1","ride"],(1,1,1),["mid","vintageMic"],"kit menor so baquetas; crash2 ausente (ride faz crash)"),
 "brushes":("Brushes Kit","Swirly Drums",["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","splash","china","cowbell"],(1,1,1),["wetAmb","cajonKick","brokenCrash"],"so vassourinhas; room=wet (nao somar dry+wet por padrao)"),
 "metal":("Metal Kit","CrocellKit",["kick","snare","tom1","tom2","floor","hihat","crash1","crash2","ride","splash","china"],(1,1,1),["ohCenter","crash3","china2","splash2"],"2 racks+2 surdos (tom3=surdo1), 3 crash/2 china/2 splash em pecas extras"),
 "extreme":("Extreme Kit","Aasimonster2",["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","splash","china"],(1,1,1),["kick2","chinaSmall8","chinaSmall10","zilbel"],"splash slot=Zilbel; DM5/trigger excluidos"),
 "naked":("Naked Kit","Naked Drums",["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride","splash","china"],(1,1,1),["kickSub","closeRoom","farRoom","midSide","snarePearl13"],"5 tons (floor=tom16), 2 caixas; crash sem mic direto"),
 "vintage":("Vintage Kit","Gogodze Phu Vol II",["kick","snare","tom1","tom2","floor","hihat","crash1","ride"],(1,1,1),["front","side"],"fonte sem crash/ride: emprestados Unruly 16/20 PROPOSTA pendente Gabriel"),
 "garage":("Garage Kit","ShittyKit",["kick","snare","tom1","floor","hihat","crash1","ride"],(1,1,1),["msRoom"],"18/14x5/12/14; pratos so OH+sala; OH/sala gravados baixos (+16/17dB na demo)"),
}
# Correcao do portao true-peak (28/12/2026, render com Studio Kit convertido;
# ver RELATORIO-RENDER.md): trim linear no master, sem tocar desenho/levadas.
# So presets medidos com audio real entram aqui; os demais aguardam pack.
MASTER_TRIM_DB={"arena-estadio-87": -4.1, "arena-natural": -1.3, "arena-punch": -4.1, "arena-seco": -3.3, "brushes-bossa-antiga": -0.1, "brushes-brush-punch": -2.1, "brushes-natural": -0.7, "brushes-seco": -2.2, "garage-ensaio-cru": -6.9, "naked-natural": -0.4, "naked-pop-moderno": -1.3, "naked-punch": -2.0, "naked-seco": -2.0, "rusty-ferrugem-80": -0.7, "rusty-punch": -3.4, "rusty-seco": -2.3, "studio-punch": -2.3, "studio-seco": -1.5}  # trim acumulado do portao (RELATORIO-RENDER-TODOS.md)
GATE_MEDIDO={"arena-arena-gated": "MEDIDO-28/12/2026 packs reais gateTP -8.72 dBTP estresseTP -3.86 dBTP demoTP -11.78 dBTP (RELATORIO-RENDER-TODOS.md)", "arena-estadio-87": "MEDIDO-28/12/2026 packs reais gateTP -7.15 dBTP estresseTP -1.09 dBTP demoTP -10.96 dBTP (RELATORIO-RENDER-TODOS.md)", "arena-natural": "MEDIDO-28/12/2026 packs reais gateTP -6.54 dBTP estresseTP -1.07 dBTP demoTP -10.47 dBTP (RELATORIO-RENDER-TODOS.md)", "arena-punch": "MEDIDO-28/12/2026 packs reais gateTP -7.84 dBTP estresseTP -1.06 dBTP demoTP -11.84 dBTP (RELATORIO-RENDER-TODOS.md)", "arena-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -7.53 dBTP estresseTP -2.32 dBTP demoTP -11.48 dBTP (RELATORIO-RENDER-TODOS.md)", "arena-seco": "MEDIDO-28/12/2026 packs reais gateTP -7.75 dBTP estresseTP -1.11 dBTP demoTP -10.47 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-bossa": "MEDIDO-28/12/2026 packs reais gateTP -9.23 dBTP estresseTP -7.70 dBTP demoTP -14.24 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-bossa-antiga": "MEDIDO-28/12/2026 packs reais gateTP -2.85 dBTP estresseTP -1.10 dBTP demoTP -10.51 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-brush-punch": "MEDIDO-28/12/2026 packs reais gateTP -2.76 dBTP estresseTP -1.12 dBTP demoTP -10.73 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-natural": "MEDIDO-28/12/2026 packs reais gateTP -3.11 dBTP estresseTP -1.13 dBTP demoTP -10.53 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -4.45 dBTP estresseTP -2.61 dBTP demoTP -11.91 dBTP (RELATORIO-RENDER-TODOS.md)", "brushes-seco": "MEDIDO-28/12/2026 packs reais gateTP -3.23 dBTP estresseTP -1.06 dBTP demoTP -10.73 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-blast": "MEDIDO-28/12/2026 packs reais gateTP -11.80 dBTP estresseTP -3.65 dBTP demoTP -11.17 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-gated-death": "MEDIDO-28/12/2026 packs reais gateTP -9.35 dBTP estresseTP -4.96 dBTP demoTP -11.36 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-natural": "MEDIDO-28/12/2026 packs reais gateTP -7.49 dBTP estresseTP -4.65 dBTP demoTP -8.63 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-punch": "MEDIDO-28/12/2026 packs reais gateTP -5.23 dBTP estresseTP -1.91 dBTP demoTP -6.94 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -9.21 dBTP estresseTP -6.65 dBTP demoTP -10.84 dBTP (RELATORIO-RENDER-TODOS.md)", "extreme-seco": "MEDIDO-28/12/2026 packs reais gateTP -5.58 dBTP estresseTP -2.70 dBTP demoTP -6.88 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-booth-emprestado": "MEDIDO-28/12/2026 packs reais gateTP -4.85 dBTP estresseTP -4.78 dBTP demoTP -8.89 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-ensaio-cru": "MEDIDO-28/12/2026 packs reais gateTP -1.22 dBTP estresseTP -1.07 dBTP demoTP -3.43 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-fita-cassete": "MEDIDO-28/12/2026 packs reais gateTP -10.55 dBTP estresseTP -8.12 dBTP demoTP -12.68 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-natural": "MEDIDO-28/12/2026 packs reais gateTP -6.06 dBTP estresseTP -4.26 dBTP demoTP -8.41 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-punch": "MEDIDO-28/12/2026 packs reais gateTP -5.01 dBTP estresseTP -5.12 dBTP demoTP -8.19 dBTP (RELATORIO-RENDER-TODOS.md)", "garage-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -6.85 dBTP estresseTP -5.01 dBTP demoTP -8.87 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-bebop-punch": "MEDIDO-28/12/2026 packs reais gateTP -4.83 dBTP estresseTP -4.83 dBTP demoTP -17.57 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-blue-note-57": "MEDIDO-28/12/2026 packs reais gateTP -6.69 dBTP estresseTP -6.78 dBTP demoTP -19.24 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-natural": "MEDIDO-28/12/2026 packs reais gateTP -6.39 dBTP estresseTP -6.63 dBTP demoTP -18.81 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -8.64 dBTP estresseTP -8.41 dBTP demoTP -19.21 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-seco": "MEDIDO-28/12/2026 packs reais gateTP -4.86 dBTP estresseTP -4.84 dBTP demoTP -17.71 dBTP (RELATORIO-RENDER-TODOS.md)", "jazz-swing-de-clube": "MEDIDO-28/12/2026 packs reais gateTP -11.16 dBTP estresseTP -10.85 dBTP demoTP -20.33 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-gated-84": "MEDIDO-28/12/2026 packs reais gateTP -10.45 dBTP estresseTP -5.78 dBTP demoTP -10.57 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-natural": "MEDIDO-28/12/2026 packs reais gateTP -6.16 dBTP estresseTP -4.55 dBTP demoTP -7.80 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-punch": "MEDIDO-28/12/2026 packs reais gateTP -5.20 dBTP estresseTP -1.66 dBTP demoTP -6.69 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -8.15 dBTP estresseTP -6.83 dBTP demoTP -9.41 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-seco": "MEDIDO-28/12/2026 packs reais gateTP -6.30 dBTP estresseTP -2.74 dBTP demoTP -6.72 dBTP (RELATORIO-RENDER-TODOS.md)", "metal-thrash-direto": "MEDIDO-28/12/2026 packs reais gateTP -10.29 dBTP estresseTP -6.77 dBTP demoTP -10.10 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-natural": "MEDIDO-28/12/2026 packs reais gateTP -5.33 dBTP estresseTP -1.11 dBTP demoTP -7.63 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-pop-moderno": "MEDIDO-28/12/2026 packs reais gateTP -5.05 dBTP estresseTP -1.14 dBTP demoTP -7.41 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-punch": "MEDIDO-28/12/2026 packs reais gateTP -4.40 dBTP estresseTP -1.06 dBTP demoTP -8.73 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -7.14 dBTP estresseTP -2.93 dBTP demoTP -9.54 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-seco": "MEDIDO-28/12/2026 packs reais gateTP -5.12 dBTP estresseTP -1.07 dBTP demoTP -7.46 dBTP (RELATORIO-RENDER-TODOS.md)", "naked-tape-pop": "MEDIDO-28/12/2026 packs reais gateTP -7.16 dBTP estresseTP -3.13 dBTP demoTP -10.30 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-estrada-de-macos": "MEDIDO-28/12/2026 packs reais gateTP -11.45 dBTP estresseTP -10.03 dBTP demoTP -15.97 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-ferrugem-80": "MEDIDO-28/12/2026 packs reais gateTP -11.38 dBTP estresseTP -1.11 dBTP demoTP -13.65 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-natural": "MEDIDO-28/12/2026 packs reais gateTP -9.09 dBTP estresseTP -5.12 dBTP demoTP -13.70 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-punch": "MEDIDO-28/12/2026 packs reais gateTP -7.96 dBTP estresseTP -1.06 dBTP demoTP -13.32 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -9.91 dBTP estresseTP -3.41 dBTP demoTP -15.37 dBTP (RELATORIO-RENDER-TODOS.md)", "rusty-seco": "MEDIDO-28/12/2026 packs reais gateTP -8.12 dBTP estresseTP -1.12 dBTP demoTP -13.12 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-natural": "MEDIDO-28/12/2026 packs reais gateTP -7.30 dBTP estresseTP -1.54 dBTP demoTP -8.69 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-punch": "MEDIDO-28/12/2026 packs reais gateTP -5.44 dBTP estresseTP -1.09 dBTP demoTP -8.28 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -9.59 dBTP estresseTP -3.89 dBTP demoTP -11.19 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-seco": "MEDIDO-28/12/2026 packs reais gateTP -6.43 dBTP estresseTP -1.12 dBTP demoTP -7.88 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-studio-79": "MEDIDO-28/12/2026 packs reais gateTP -10.07 dBTP estresseTP -3.94 dBTP demoTP -10.09 dBTP (RELATORIO-RENDER-TODOS.md)", "studio-worship": "MEDIDO-28/12/2026 packs reais gateTP -9.15 dBTP estresseTP -5.35 dBTP demoTP -10.38 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-demo-k7": "MEDIDO-28/12/2026 packs reais gateTP -9.69 dBTP estresseTP -5.10 dBTP demoTP -10.96 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-natural": "MEDIDO-28/12/2026 packs reais gateTP -4.53 dBTP estresseTP -6.22 dBTP demoTP -7.46 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-punch": "MEDIDO-28/12/2026 packs reais gateTP -5.54 dBTP estresseTP -2.83 dBTP demoTP -6.89 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-punk-de-quarto": "MEDIDO-28/12/2026 packs reais gateTP -8.07 dBTP estresseTP -4.10 dBTP demoTP -9.47 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-sala-grande": "MEDIDO-28/12/2026 packs reais gateTP -6.90 dBTP estresseTP -8.48 dBTP demoTP -10.06 dBTP (RELATORIO-RENDER-TODOS.md)", "unruly-seco": "MEDIDO-28/12/2026 packs reais gateTP -3.81 dBTP estresseTP -4.45 dBTP demoTP -6.23 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-lo-fi-73": "MEDIDO-28/12/2026 packs reais gateTP -10.52 dBTP estresseTP -10.72 dBTP demoTP -16.39 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-natural": "MEDIDO-28/12/2026 packs reais gateTP -7.07 dBTP estresseTP -7.15 dBTP demoTP -13.40 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-punch": "MEDIDO-28/12/2026 packs reais gateTP -3.97 dBTP estresseTP -4.04 dBTP demoTP -11.84 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-sala-grande-morta": "MEDIDO-28/12/2026 packs reais gateTP -8.99 dBTP estresseTP -8.53 dBTP demoTP -15.45 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-seco": "MEDIDO-28/12/2026 packs reais gateTP -5.19 dBTP estresseTP -5.28 dBTP demoTP -11.10 dBTP (RELATORIO-RENDER-TODOS.md)", "vintage-seul-1973": "MEDIDO-28/12/2026 packs reais gateTP -4.87 dBTP estresseTP -4.70 dBTP demoTP -12.58 dBTP (RELATORIO-RENDER-TODOS.md)"}
PERC_TRIM_DB={"percussao-bossa-percussiva": -1.5, "percussao-cajon-acustico": -1.5, "percussao-igreja-ambiente": -1.5, "percussao-natural": -1.5, "percussao-pagode": -1.5}
PERC_GATE_MEDIDO={"percussao-bobobo-ensemble": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.30 dBTP estresseTP -1.30 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-bossa-percussiva": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.09 dBTP estresseTP -1.09 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-cajon-acustico": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.09 dBTP estresseTP -1.09 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-igreja-ambiente": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.09 dBTP estresseTP -1.09 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-natural": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.09 dBTP estresseTP -1.09 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-objetos-sommerhack": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.10 dBTP estresseTP -1.21 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-pagode": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -1.09 dBTP estresseTP -1.09 dBTP (RELATORIO-RENDER-TODOS.md)", "percussao-samba-de-enredo": "MEDIDO-28/12/2026 pack real (pecas ausentes silenciosas) gateTP -2.08 dBTP estresseTP -2.20 dBTP (RELATORIO-RENDER-TODOS.md)"}
ROOMS={"seco":("Seco",None,0,0),"garagem":("Garagem",0.6,8,1.0),"estudio-pequeno":("Estudio Pequeno",0.8,12,1.0),
"estudio-principal":("Estudio Principal",1.4,25,1.0),"clube":("Clube",1.1,18,1.0),"sala-grande":("Sala Grande",2.2,40,1.0),
"igreja":("Igreja",3.5,55,1.0),"estadio":("Estadio",3.0,80,1.0),"plate":("Plate (mixer, sem trocar cenario)",1.8,15,1.0),
"gated":("Gated (mixer, sem trocar cenario)",0.45,5,1.0)}
# arquetipo: sala, mix, ohDb, roomDb, parReturn, master, human(vel%,timingMs), compGlobal(thr,ratio,atk,rel), eqBias(kickLF,snareHMF,hatHF), tune, faderBias
ARCH={
 "natural": dict(room="estudio-principal",mix=.22,oh=-4,roomDb=-10,par=-30,master=-5,hum=(8,4),comp=(-18,2.5,18,180),eq=(1,1,0),tune=0,fad=0,sendRev=.25,sendPar=.05),
 "punch":   dict(room="estudio-pequeno",mix=.12,oh=-8,roomDb=-16,par=-11,master=-6,hum=(5,2),comp=(-22,4,6,110),eq=(3.5,3,2),tune=-.3,fad=1,sendRev=.12,sendPar=.55),
 "sala-grande":dict(room="sala-grande",mix=.42,oh=-2,roomDb=-5,par=-18,master=-6,hum=(10,6),comp=(-16,2,25,260),eq=(1.5,.5,-1),tune=0,fad=-.5,sendRev=.55,sendPar=.18),
 "seco":    dict(room="seco",mix=0,oh=-9,roomDb=-99,par=-26,master=-4.5,hum=(6,3),comp=(-20,3,10,140),eq=(.5,1.5,1),tune=.2,fad=.5,sendRev=0,sendPar=.12),
 "vintage": dict(room="plate",mix=.30,oh=-6,roomDb=-14,par=-20,master=-5.5,hum=(12,8),comp=(-20,6,2,90),eq=(2,-2,-4),tune=-.7,fad=0,sendRev=.45,sendPar=.25,gatedSnare=True),
}
GENRE={ # kit: nome, intencao, overrides arch-like, swaps, articulacao, eqExtra, tuneExtra
 "studio":("Worship","worship/pop BR: caixa grande molhada, bumbo redondo, pratos lavando sem cobrir voz",
   dict(room="igreja",mix=.5,oh=-1,roomDb=-4,par=-16,master=-6.5,hum=(7,6),comp=(-18,3,20,300),eq=(3,1.5,-1.5),tune=-.45,fad=-.5,sendRev=.85,sendPar=.3),
   {"snare":"frankensnare:birch-14x8","crash1":"arena:crash1","crash2":"naked:crash2","ride":"studio:ride","hihat":"studio:hihat-paiste602"},"sticks"),
 "arena":("Estadio 87","rock de arena: surdos enormes, china no refrao, cauda longa controlada",
   dict(room="estadio",mix=.4,oh=-2,roomDb=-4,par=-13,master=-6.5,hum=(6,4),comp=(-21,4,8,200),eq=(4,3,1.5),tune=-.5,fad=1,sendRev=.5,sendPar=.45),
   {"kick":"arena:kickL+kickR-alt"},"sticks"),
 "rusty":("Estrada de Macos","folk/indie com macos e vassourinhas: tons cantando, ataque macio, stack como textura",
   dict(room="clube",mix=.28,oh=-3,roomDb=-99,par=-24,master=-5,hum=(14,10),comp=(-16,2,35,300),eq=(1,-1,-2),tune=-.4,fad=-1,sendRev=.4,sendPar=.08),
   {"crash2":"rusty:stack-3pratos","ride":"rusty:sizzle-ride19"},"mallets+brushes"),
 "unruly":("Punk de Quarto","lo-fi alto e sujo: esteiras simpatizando, woodblock seco, nada polido",
   dict(room="garagem",mix=.3,oh=-4,roomDb=-99,par=-12,master=-6,hum=(15,9),comp=(-24,8,1,70),eq=(2,4,3),tune=.4,fad=1.5,sendRev=.35,sendPar=.6),
   {"cowbell":"unruly:woodblock"},"sticks+brushes"),
 "jazz":("Swing de Clube","ride mandando, bumbo pena, caixa conversando; dinamica intacta",
   dict(room="clube",mix=.25,oh=-1,roomDb=-8,par=-32,master=-5,hum=(16,12),comp=(-14,1.8,40,320),eq=(0,1,1),tune=.3,fad=-2,sendRev=.3,sendPar=.02),
   {},"sticks"),
 "brushes":("Bossa","vassourinha varrendo, surdo de bossa no floor abafado, prato sussurrando",
   dict(room="estudio-pequeno",mix=.18,oh=-3,roomDb=-12,par=-30,master=-5,hum=(13,11),comp=(-15,2,45,350),eq=(1.5,-.5,-1.5),tune=-.2,fad=-2,sendRev=.3,sendPar=.03),
   {"kick":"brushes:cajon-pedal"},"brushes-stir"),
 "metal":("Thrash Direto","pedal duplo definido, caixa cortante, pratos curtos no ouvido",
   dict(room="garagem",mix=.16,oh=-7,roomDb=-13,par=-8,master=-7,hum=(2,1),comp=(-26,7,1,55),eq=(2,5.5,4.5),tune=.6,fad=2,sendRev=.18,sendPar=.85),
   {},"sticks-doublekick"),
 "extreme":("Blast","blast beat legivel: bumbos alternados secos, caixa como tiro, china pequena marcando",
   dict(room="seco",mix=0,oh=-12,roomDb=-20,par=-9,master=-7,hum=(2,1),comp=(-25,6,1.5,60),eq=(2.5,5,4),tune=.5,fad=1.5,sendRev=0,sendPar=.7),
   {"kick":"extreme:kickL+kickR-alt","china":"extreme:china-small10","splash":"extreme:zilbel"},"sticks-blast"),
 "naked":("Pop Moderno","pop limpo e caro: sub no bumbo, caixa Ayotte estalando, sala far dosada",
   dict(room="plate",mix=.34,oh=-3,roomDb=-6,par=-17,master=-5.5,hum=(8,5),comp=(-19,3,16,240),eq=(2.5,2.5,3.5),tune=.3,fad=.5,sendRev=.5,sendPar=.3),
   {"snare":"naked:ayotte-14x5"},"sticks"),
 "vintage":("Seul 1973","lo-fi morto tipo Kim Jung Mi: abafado, fase torta de proposito, prato emprestado escurecido",
   dict(room="seco",mix=0,oh=-5,roomDb=-9,par=-22,master=-5,hum=(12,9),comp=(-19,5,4,100),eq=(3,-3,-6),tune=-1,fad=-.5,sendRev=0,sendPar=.2),
   {"crash1":"unruly:crash16-emprestado","ride":"unruly:ride20-emprestado"},"sticks"),
 "garage":("Ensaio Cru","garagem de verdade: OH/sala altos, close cru, zero maquiagem",
   dict(room="garagem",mix=.45,oh=6,roomDb=4,par=-34,master=-6,hum=(17,13),comp=(-12,1.5,30,300),eq=(-1,-1,-1),tune=-.3,fad=-1.5,sendRev=.45,sendPar=.02),
   {},"sticks"),
}
NAMES={ # nomes por kit p/ 5 arquetipos (funcao igual, nome do kit)
 "vintage":{"vintage":"Lo-Fi 73","sala-grande":"Sala Grande Morta"},
 "metal":{"vintage":"Gated 84"},"extreme":{"vintage":"Gated Death","sala-grande":"Estadio do Blast"},
 "jazz":{"punch":"Bebop Punch","vintage":"Blue Note 57"},"brushes":{"punch":"Brush Punch","vintage":"Bossa Antiga"},
 "garage":{"vintage":"Fita Cassete","seco":"Booth Emprestado"},"rusty":{"vintage":"Ferrugem 80"},
 "unruly":{"vintage":"Demo K7"},"arena":{"vintage":"Arena Gated"},"naked":{"vintage":"Tape Pop"},
 "studio":{"vintage":"Studio 79"}}
INTENT={"natural":"kit como gravado, equilibrio de disco sem efeito de genero","punch":"close na frente, paralelo esmagando, sala curta",
"sala-grande":"a sala-assinatura: OH/room e reverb grandes, kit respirando","seco":"booth seco, so close+OH, p/ programar e mixar do zero",
"vintage":"plate/gated na caixa, agudos domados, compressao anos 70/80"}
def slug(s):
 s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
 return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def eq(slot,a,kit):
 lf,hmf,hf=a["eq"]; base={"kick":(60,300,3500,8000),"snare":(180,450,4500,9000),"hihat":(300,900,6000,12000)}
 f=base.get(slot,(100,500,4000,10000))
 g={"kick":(lf,-2,1,hf*.5),"snare":(lf*.6,-1.5,hmf,hf),"hihat":(-4,-2,0,hf),"ride":(-3,-1,0,hf*.8),
    "crash1":(-4,-1,0,hf),"crash2":(-4,-1,0,hf),"china":(-4,0,1,hf),"splash":(-4,0,0,hf)}
 gg=g.get(slot,(lf*.8,-2.5,.5,hf*.4))
 if kit in("jazz","brushes") and a is not ARCH["vintage"]: gg=tuple(x*.55 for x in gg)
 if kit in("metal","extreme") and slot=="kick": gg=(gg[0],-6,3.5,3)  # scoop + click
 on=any(abs(x)>.4 for x in gg)
 band=lambda fr,gn,q,bell=None: dict(freqHz=fr,gainDb=round(gn,1),q=q,**({"bell":bell} if bell is not None else {}))
 return dict(on=bool(on),lf=band(f[0],gg[0],.8,False),lmf=band(f[1],gg[1],1.1),hmf=band(f[2],gg[2],1.0),hf=band(f[3],gg[3],.7,False))
def comp(slot,a,kit):
 thr,ratio,atk,rel=a["comp"]
 if slot in("crash1","crash2","ride","hihat","china","splash"): thr+=6;ratio=max(1.5,ratio-1.5)
 if slot=="kick": thr-=2
 if kit in("jazz","brushes"): ratio=min(ratio,2.2);atk=max(atk,30)
 return dict(on=True,thresholdDb=thr,ratio=ratio,attackMs=atk,fastAttack=bool(atk<=3),releaseMs=rel,makeupDb=round(min(8,max(0,(ratio-1)*1.2)),1))
def build(kit,arch_id,a,name,intent,swaps=None,artic="sticks"):
 kname,src,present,mics,extras,note=KITS[kit]; swaps=swaps or {}
 # vintage arquetipo: gated na caixa via send alto + plate; sala fica plate
 pieces={}; strips=[]
 for s in SLOTS:
  pres=s in present
  tune=round(a["tune"]+({"kick":-.2,"snare":.2,"floor":-.3}.get(s,0)),2) if pres else 0
  mic=dict(closeDb=0 if pres else None,
           overheadDb=(round(a["oh"]+({"hihat":2,"ride":2,"crash1":2,"crash2":2}.get(s,0)),1) if pres and mics[1] else None),
           roomDb=(round(a["roomDb"],1) if pres and mics[2] and a["roomDb"]>-90 else None))
  if kit=="garage" and pres and s in("crash1","ride","hihat"): mic["closeDb"]=None;mic["overheadDb"]=round(a["oh"]+14,1);mic["roomDb"]=round(a["roomDb"]+15,1) if a["roomDb"]>-90 else None
  if kit=="naked" and s.startswith("crash"): mic["closeDb"]=None
  pieces[s]=dict(pieceId=swaps.get(s,f"{kit}:{s}"),sourceKit=swaps.get(s,kit).split(":")[0],present=pres,
    articulationSet=artic if pres else None,volumeDb=round(a["fad"]+({"kick":1,"snare":1.5,"hihat":-2,"ride":-1}.get(s,0)),1) if pres else None,
    tuneSemitones=tune,micGainDb=mic)
  send_r=a["sendRev"]*(1.6 if (a.get("gatedSnare") and s=="snare") else 1)
  strips.append(dict(slot=s,present=pres,eq=eq(s,a,kit),comp=comp(s,a,kit),
    faderDb=round(a["fad"]+({"kick":.5,"snare":1,"hihat":-2.5,"crash1":-3,"crash2":-3,"ride":-2,"china":-4,"splash":-5}.get(s,0)),1) if pres else -60,
    pan=PAN[s],sendReverb=round(min(1,send_r),2) if pres else 0,sendParallel=round(a["sendPar"]*(1 if s in("kick","snare","tom1","floor") else .35),2) if pres else 0,
    mute=not pres,solo=False,phaseInvert=False,route="master"))
 room=a["room"]; rname,rt60,pred,_=ROOMS[room]
 return dict(schemaVersion=1,status="APROVADO-por-Gabriel-2026-12-29",id=f"{kit}-{slug(name)}",name=name,kit=kit,kitName=kname,
  source=src,archetype=arch_id,intent=intent,articulationSet=artic,
  visualNote="branco perolado (identidade do preset Worship)" if name=="Worship" else None,
  pieces=pieces,mixer=dict(strips=strips,buses=dict(
    overhead=dict(faderDb=a["oh"],eq=dict(on=True,hfGainDb=-1 if arch_id=="vintage" else 0),note="bus c/ strip completa = proposta pendente Gabriel (MOTOR-NOVO fila 1)"),
    room=dict(faderDb=(a["roomDb"] if a["roomDb"]>-90 else -60),note="separado do reverb; null/ausente onde a fonte nao tem room"),
    parallel=dict(thresholdDb=-30,ratio=8,attackMs=1,fastAttack=True,releaseMs=120,makeupDb=6,returnDb=a["par"]),
    reverb=dict(returnDb=round(-18+a["mix"]*22,1),type=room),
    master=dict(faderDb=round(a["master"]+MASTER_TRIM_DB.get(f"{kit}-{slug(name)}",0),2),limiter="sem limiter escondido; trim no preset",**({"trimPortaoDb":MASTER_TRIM_DB[f"{kit}-{slug(name)}"]} if f"{kit}-{slug(name)}" in MASTER_TRIM_DB else {})))),
  room=dict(id=room,name=rname,rt60TargetS=rt60,preDelayMs=pred,mixKnob=a["mix"],size=1.0,dampingHigh=.5,dampingLow=.4,width=1.0,
    note="Seco=bypass, knob sem reverb p/ dosar" if room=="seco" else "knob na tela do kit = mesmo parametro do return"),
  humanization=dict(velocityPct=a["hum"][0],timingMs=a["hum"][1],seed="fixa-ao-carregar-preset",
    note="timing vale p/ groove/audicao; MIDI ao vivo opcional c/ latencia declarada (decisao pendente)"),
  extrasDisponiveis=extras,coerenciaKit=note,
  gate=dict(renderRequired=True,truePeakMaxDbTP=-1.0,oversampling="4x",status=GATE_MEDIDO.get(f"{kit}-{slug(name)}","NAO-RENDERIZADO-depende-conversao-samples"),
    regra="preset que clipa volta p/ trim no preset; nao entra sem medicao"),
  caveats=["valores de desenho, calibrar de ouvido com packs reais","esquema 6/kit e proposta nao aprovada"])
def main():
 index=[]
 for kit in KITS:
  os.makedirs(os.path.join(ROOT,kit),exist_ok=True)
  presets=[]
  for i,arch in enumerate(["natural","punch","sala-grande","seco","vintage"],1):
   name=NAMES.get(kit,{}).get(arch,arch.replace("-"," ").title())
   if arch=="sala-grande" and kit not in NAMES.get(kit,{}): name="Sala Grande"
   artic="brushes" if kit=="brushes" else ("mallets" if kit=="rusty" and arch=="natural" else "sticks")
   swaps={}
   if kit=="vintage": swaps={"crash1":"unruly:crash16-emprestado","ride":"unruly:ride20-emprestado"}
   if kit=="rusty" and arch=="vintage": swaps={"crash2":"rusty:sizzle-crash17","ride":"rusty:sizzle-ride19"}
   if arch=="vintage" and kit in("studio","arena","naked"): swaps["snare"]="frankensnare:maple-14x6.5-muted"
   if arch=="punch" and kit in("studio","arena","metal"): swaps["hihat"]="hat-with-the-phat:20pol" if kit=="studio" else swaps.get("hihat",f"{kit}:hihat")
   a=dict(ARCH[arch]);
   if arch=="vintage" and kit in("metal","extreme","arena"): a["room"]="gated"  # 1 motor: plate OU gated, nao os dois
   presets.append(build(kit,arch,a,name,INTENT[arch],swaps,artic))
  gname,gintent,ga,gswaps,gartic=GENRE[kit]
  presets.append(build(kit,"genero",ga,gname,gintent,gswaps,gartic))
  for i,p in enumerate(presets,1):
   fn=f"{i:02d}-{slug(p['name'])}.json"; path=os.path.join(ROOT,kit,fn)
   json.dump(p,open(path,"w"),ensure_ascii=False,indent=1)
   index.append(dict(kit=kit,n=i,name=p["name"],archetype=p["archetype"],room=p["room"]["id"],file=f"{kit}/{fn}"))
 # percussao: 8 layouts, strips remapeadas (proposta MOTOR-NOVO fila 5)
 perc=[("Natural","cena principal como gravada","estudio-principal",.2,8,5),
  ("Samba de Enredo","surdo marcando, caixa/tamborim na frente, agogo cortando","clube",.25,10,7),
  ("Pagode","pandeiro e tantan perto, cavaco imaginario nao entra","estudio-pequeno",.15,11,8),
  ("Bossa Percussiva","shaker/cabasa sussurrando, congas macias","estudio-pequeno",.18,12,10),
  ("Bobobo Ensemble","5 bobobo ganenses + cajon Gogodze, grave mandando","sala-grande",.35,9,6),
  ("Cajon Acustico","cajon grave/slap/tap + shaker, trio acustico","clube",.22,12,9),
  ("Igreja Ambiente","percussao de worship: shaker, tambourine, mark tree na cauda","igreja",.45,8,6),
  ("Objetos Sommerhack","tronco/cadeira/palma/vidro: foley ritmico seco","seco",0,13,8)]
 layouts={"Natural":["cajon","quinto","conga","tumba","bongo-macho","bongo-hembra","timbale-agudo","timbale-grave","surdo","cowbell","agogo","pandeiro","tamborim","maracas"],
  "Samba de Enredo":["surdo","caixa-samba12","tamborim","agogo","pandeiro","cuica","repinique=caixa-samba12","chocalho=shaker","surdo2=surdo","cowbell","agogo","pandeiro","tamborim","maracas"],
  "Bobobo Ensemble":["bobobo-bass","bobobo-tenorL","bobobo-tenorS","bobobo-trebleL","bobobo-trebleS","cajon-gogodze","claves","shaker","frame-drum","cowbell","agogo","tambourine","woodblock-agudo","maracas"],
  "Objetos Sommerhack":["tronco","cadeira","palma","estalo","obturador","vidro-colher","xicara","caneca-metal","claves","woodblock-grave","woodblock-agudo","tambourine","ratchet","slapstick"]}
 os.makedirs(os.path.join(ROOT,"percussao"),exist_ok=True)
 for i,(name,intent,room,mix,vel,tim) in enumerate(perc,1):
  lay=layouts.get(name,layouts["Natural"])
  strips=[dict(strip=n+1,label=lay[n],faderDb=round(1.5-n*.25,1),pan=round(-.6+n*(1.2/13),2),
    eq=dict(on=True,lfGainDb=2 if n<3 else -2,hfGainDb=1.5),comp=dict(on=True,thresholdDb=-18,ratio=2.5,attackMs=15,releaseMs=200,makeupDb=2),
    sendReverb=round(mix,2),sendParallel=.05,mute=False) for n in range(14)]
  p=dict(schemaVersion=1,status="APROVADO-por-Gabriel-2026-12-29",id=f"percussao-{slug(name)}",name=name,kit="percussao",
   archetype="percussao",intent=intent,layoutStrips=lay,mixer=dict(strips=strips,buses=dict(parallel=dict(returnDb=-22),
   reverb=dict(returnDb=round(-18+mix*22,1),type=room),master=dict(faderDb=round(-5.5+PERC_TRIM_DB.get(f"percussao-{slug(name)}",0),2),**({"trimPortaoDb":PERC_TRIM_DB[f"percussao-{slug(name)}"]} if f"percussao-{slug(name)}" in PERC_TRIM_DB else {})))),
   room=dict(id=room,name=ROOMS[room][0],rt60TargetS=ROOMS[room][1],preDelayMs=ROOMS[room][2],mixKnob=mix),
   humanization=dict(velocityPct=vel,timingMs=tim),
   fontes="36 hibridos VCSL/FreePats CC0 + sintese propria + Gogodze Vol I + Sommerhack CC-BY (excluir truncados/clipados)",
   caveats=["djembe Swirly e brush, nao bass/tone/slap de mao (pendente Gabriel)","strips remapeadas = proposta pendente"],
   gate=dict(renderRequired=True,truePeakMaxDbTP=-1.0,status=PERC_GATE_MEDIDO.get(f"percussao-{slug(name)}","NAO-RENDERIZADO")))
  fn=f"{i:02d}-{slug(name)}.json";json.dump(p,open(os.path.join(ROOT,"percussao",fn),"w"),ensure_ascii=False,indent=1)
  index.append(dict(kit="percussao",n=i,name=name,archetype="percussao",room=room,file=f"percussao/{fn}"))
 json.dump(dict(status="PROPOSTA 6/kit nao aprovada por Gabriel",totalKits=66,totalPercussao=8,presets=index),
   open(os.path.join(ROOT,"index.json"),"w"),ensure_ascii=False,indent=1)
 print(f"{len(index)} presets gerados (66 kits + 8 percussao)")
if __name__=="__main__": main()
