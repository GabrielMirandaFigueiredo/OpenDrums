#!/usr/bin/env python3
"""OpenDrums - biblioteca de grooves nova, composta por regra musical (28/12/2026).
Gera JSON + MIDI por groove em grooves/ e demos WAV em demos/grooves/.
Samples: Studio Kit/DRSKit (sfzinstruments/DrumGizmo.DRSKit, CC-BY 4.0), cache
das demos anteriores em /tmp/drskit/wav; percussao: Gogodze Phu Vol I
(Karoryfer, CC0) em /tmp/gogodze/vol1. Nenhum groove/sample do clone antigo.
Grade: 16 passos/compasso (semicolcheias) em 4/4; 12 passos em 3/4 e 6/8.
Chars: X=1.00 x=0.75 m=0.55 g=0.32 (ghost) .=silencio.
"""
import json, math, os, random, struct, wave
import numpy as np

SR = 48000
VEL = {'X': 1.0, 'x': 0.75, 'm': 0.55, 'g': 0.32}
# Notas TODAS dentro do mapa MIDI padrao do plugin (engine.hpp
# defaultMidiTarget: 35-57). Antes agogo=67/shaker=70/clap=39 caiam fora do
# mapa e ficavam MUDOS no plugin -- parte de o samba "nao parecer samba".
# Mapeamento de percussao p/ o kit: surdo1(marcacao, o mais grave)=kick 36,
# surdo2(resposta)=floor 43, surdo3(corte)=tom3 45, tamborim=tambourine 54,
# agogo grave=cowbell 56, agogo agudo=ride bell 53, chocalho=hat 42,
# shaker=tambourine 54 (fora do samba), clap=rimshot 40.
GM = {'kick':36,'snare':38,'rim':37,'hat':42,'hatopen':46,'hatfoot':44,'tom1':50,
      'tom2':47,'floor':43,'crash':49,'ride':51,'ridebell':53,'surdo1':36,
      'surdo2':43,'surdo3':45,'tamborim':54,'shaker':54,'agogo':56,'agogo_hi':53,
      'caixa':38,'repique':48,
      'cajon_bass':36,'cajon_slap':38,'cajon_tap':37,'bobobo_bass':41,
      'bobobo_tenor':45,'bobobo_tenor2':47,'clap':40}

def B(**kw): return kw  # um compasso: peca -> grade

GROOVES = []
def G(style, name, bpm, meter, feel, swing, sections, note):
    GROOVES.append(dict(style=style, name=name, bpm=bpm, meter=meter, feel=feel,
                        swing=swing, sections=sections, note=note))

# ---------------- ROCK ----------------
G('Rock','Rock Estrada',112,'4/4',{'snare_ms':6,'jitter_ms':5},0.0,{
 'intro':[B(kick='X.......X.......',floor='X.......X.......',hat='x...x...x...x...'),
          B(kick='X.......X...x...',floor='X.......X.......',snare='............mmmm',hat='x...x...x...x...')],
 'verse':[B(hat='X.x.X.x.X.x.X.x.',kick='X.......X..x....',snare='....X.......X...'),
          B(hat='X.x.X.x.X.x.X.x.',kick='X.......X..x..x.',snare='....X.......X.g.')],
 'chorus':[B(crash='X...............',ride='X.x.X.x.X.x.X.x.',kick='X.....x.X.......',snare='....X.......X...'),
           B(ride='X.x.X.x.X.x.X.x.',kick='X.....x.X..x....',snare='....X.......X...',hatopen='..............x.')],
 'fill':[B(snare='mmmmxxxxxxxx....',tom1='............XX..',tom2='..............XX',kick='X...............')]},
 'Backbeat 2 e 4, chimbal em colcheias no verso, ride+crash no refrao, virada descendente caixa->tons.')
G('Rock','Rock Arrastado',84,'4/4',{'snare_ms':10,'jitter_ms':6},0.06,{
 'intro':[B(kick='X...............',floor='X.......x.......',hat='....x.......x...'),
          B(kick='X......x........',snare='............mmmm',hat='x...x...x...x...')],
 'verse':[B(hat='x.g.x.g.x.g.x.g.',kick='X.....x.........',snare='........X.......'),
          B(hat='x.g.x.g.x.g.x.g.',kick='X.....x...x.....',snare='........X...g...')],
 'chorus':[B(crash='X...............',hatopen='X...x...X...x...',kick='X.....x.X.......',snare='....X.......X...'),
           B(hatopen='X...x...X...x...',kick='X.....x.X.....x.',snare='....X.......X...')],
 'fill':[B(floor='X...x...X...x...',tom1='....x.......x...',snare='..............mm',kick='X...............')]},
 'Meio-tempo no verso (caixa so no 3), refrao abre para 2 e 4 com chimbal aberto.')

# ---------------- POP ----------------
G('Pop','Pop Pista Leve',104,'4/4',{'snare_ms':2,'jitter_ms':3},0.0,{
 'intro':[B(kick='X...X...X...X...',hat='..x...x...x...x.'),
          B(kick='X...X...X...X...',hat='..x...x...x...x.',snare='............mmmm')],
 'verse':[B(kick='X...X...X...X...',snare='....X.......X...',hat='..x...x...x...x.'),
          B(kick='X...X...X...X..x',snare='....X.......X...',hat='..x...x...x...x.')],
 'chorus':[B(crash='X...............',kick='X...X...X...X...',snare='....X.......X...',hatopen='..x...x...x...x.'),
           B(kick='X...X...X...X...',clap='....X.......X...',snare='....x.......x...',hatopen='..x...x...x...x.')],
 'fill':[B(snare='..m...m...m.mmmm',kick='X.......X.......',hat='x...x...x...x...')]},
 'Four-on-the-floor, chimbal no contratempo, clap dobrando a caixa no refrao.')
G('Pop','Pop Sincopado',92,'4/4',{'snare_ms':5,'jitter_ms':5},0.08,{
 'intro':[B(rim='X...x...X...x...',kick='X...............'),
          B(rim='X...x...X...x...',kick='X......x........',hat='....x.......x...')],
 'verse':[B(hat='XggxXggxXggxXggx',kick='X......x..x.....',snare='....X.......X...'),
          B(hat='XggxXggxXggxXggx',kick='X......x..x...x.',snare='....X..g....X.g.')],
 'chorus':[B(crash='X...............',hat='X.x.X.x.X.x.X.x.',kick='X..x....X..x....',snare='....X.......X...'),
           B(hat='X.x.X.x.X.x.X.x.',kick='X..x....X..x..x.',snare='....X.......X...',hatopen='..............x.')],
 'fill':[B(snare='g.g.m.m.x.x.XXXX',kick='X.......X.......')]},
 'Bumbo sincopado (1, o "e" do 3), ghost notes, chimbal em semicolcheias suaves.')

# ---------------- WORSHIP ----------------
G('Worship','Worship Anthem',72,'4/4',{'snare_ms':8,'jitter_ms':6},0.0,{
 'intro':[B(kick='X...............',rim='....x.......x...',hat='x.......x.......'),
          B(kick='X.......x.......',floor='X...............',rim='....x.......x...',hat='x...x...x...x...')],
 'verse':[B(floor='X.....x.X.......',tom1='......x.....x...',rim='....x.......x...',hat='x...x...x...x...'),
          B(floor='X.....x.X.......',tom1='......x...x.x...',rim='....x.......x...',hat='x...x...x...x...')],
 'chorus':[B(crash='X...............',ride='X.x.X.x.X.x.X.x.',kick='X.....x.X.......',snare='....X.......X...',floor='X...............'),
           B(ride='X.x.X.x.X.x.X.x.',kick='X.....x.X..x....',snare='....X.......X...',crash='........x.......')],
 'fill':[B(floor='X...X...X...X...',tom1='....X.......X...',snare='..............mm',kick='X...............')]},
 'Verso de tons (tom groove), refrao grande com ride lavado e crash no 3 do 2o compasso.')
G('Worship','Worship Balada 6/8',60,'6/8',{'snare_ms':8,'jitter_ms':6},0.0,{
 'intro':[B(kick='X...........',rim='...x.....x..',hat='x..x..x..x..'),
          B(kick='X.....x.....',rim='...x.....x..',hat='x..x..x..x..')],
 'verse':[B(kick='X.....x.....',snare='...X.....X..',hat='x.x.x.x.x.x.'),
          B(kick='X.....x...x.',snare='...X.....X..',hat='x.x.x.x.x.x.',floor='..........x.')],
 'chorus':[B(crash='X...........',ride='X.x.X.x.X.x.',kick='X..x..x.....',snare='...X.....X..'),
           B(ride='X.x.X.x.X.x.',kick='X..x..x...x.',snare='...X.....X..')],
 'fill':[B(tom1='x..x..x.....',floor='...x..x..x..',snare='..........mm',kick='X...........')]},
 'Balada em 6/8: bumbo no 1 e no 4, caixa nas segundas seminimas pontuadas.')

# ---------------- BOSSA NOVA ----------------
G('Bossa Nova','Bossa Classica',76,'4/4',{'snare_ms':3,'jitter_ms':4},0.10,{
 'intro':[B(rim='X..x..x.....x...',kick='m......m........',hatfoot='....x.......x...'),
          B(rim='....x.....x.....',kick='m......m........',hatfoot='....x.......x...',hat='x.x.x.x.x.x.x.x.')],
 'verse':[B(rim='X..x..x.....x...',kick='m......mm......m',hat='x.x.x.x.x.x.x.x.',hatfoot='....x.......x...'),
          B(rim='....x.....x.....',kick='m......mm......m',hat='x.x.x.x.x.x.x.x.',hatfoot='....x.......x...')],
 'chorus':[B(rim='X..x..x.....x...',kick='m......mm......m',ride='x.x.x.x.x.x.x.x.',hatfoot='....x.......x...'),
           B(rim='....x.....x...x.',kick='m......mm....x.m',ride='x.x.x.x.x.x.x.x.',hatfoot='....x.......x...')],
 'fill':[B(rim='x..x..x..x..x...',kick='m......mm.......',hat='x.x.x.x.x.x.x.x.')]},
 'Rim click com o desenho classico de 2 compassos, bumbo-surdo suave antecipando o 3, pe de chimbal em 2 e 4.')
G('Bossa Nova','Bossa Moderna',96,'4/4',{'snare_ms':2,'jitter_ms':4},0.08,{
 'intro':[B(ride='x.x.x.x.x.x.x.x.',kick='m......m........',rim='..x.....x.......'),
          B(ride='x.x.x.x.x.x.x.x.',kick='m......m........',rim='X..x..x.....x...')],
 'verse':[B(ride='x.x.x.x.x.x.x.x.',rim='X..x..x.....x...',kick='m......mm......m',snare='..g...g...g...g.'),
          B(ride='x.x.x.x.x.x.x.x.',rim='....x.....x.....',kick='m......mm......m',snare='..g...g...g...g.')],
 'chorus':[B(ride='X.x.X.x.X.x.X.x.',rim='X..x..x.....x...',kick='m..m...mm......m',hatfoot='....x.......x...'),
           B(ride='X.x.X.x.X.x.X.x.',rim='....x.....x...x.',kick='m..m...mm....x.m',hatfoot='....x.......x...')],
 'fill':[B(snare='g.g.m.m.x.x.....',tom1='............x...',floor='..............x.',kick='m.......m.......')]},
 'Bossa mais rapida, ride em colcheias, ghosts de caixa entre os rim clicks.')

# ---------------- SAMBA ----------------
# Grade de 16 semicolcheias = 2 compassos de 2/4 (o samba e "em dois", peso
# no tempo 2). Papéis autênticos (pesquisa 31/12/2026, ver biblioteca/MANIFEST):
# surdo de 1a (marcacao, mais grave/aberto) no 2 de cada 2/4 (passos 4 e 12);
# surdo de 2a (resposta, mais leve) no 1 (passos 0 e 8); surdo de 3a (corte)
# sincopado entre eles; tamborim teleco-teco = linha do partido alto
# (passos 0,3,6,9,11,14 -- assimetrica nos 2 compassos, NAO repete por
# compasso); caixa em semicolcheias continuas acentuando a 4a de cada tempo;
# chocalho (hat) continuo acentuando 2a/4a; agogo de dois sons (grave/agudo)
# em figura sincopada; repique faz chamadas/viradas SOBRE a marcacao (a
# bateria nao para). Antes: tamborim igual nos 2 compassos, caixa acentuando
# a 1a semicolcheia, sem corte, sem pe de chimbal e agogo/shaker mudos (fora
# do mapa MIDI) -- por isso nao parecia samba.
G('Samba','Samba de Enredo',132,'4/4',{'snare_ms':2,'jitter_ms':4},0.0,{
 'intro':[B(surdo2='x.......x.......',surdo1='....X.......X...',repique='X..x..x...x.xxx.',caixa='....ggmX....ggmX',hat='gmgXgmgXgmgXgmgX'),
          B(surdo2='x.......x.......',surdo1='....X.......X...',surdo3='......x.......x.',tamborim='X..x..x..x.x..x.',caixa='ggmXggmXggmXggmX',hat='gmgXgmgXgmgXgmgX',repique='..............xx')],
 'verse':[B(surdo2='x.......x.......',surdo1='....X.......X...',surdo3='......x.......x.',tamborim='X..x..x..x.x..x.',caixa='ggmXggmXggmXggmX',hat='gmgXgmgXgmgXgmgX'),
          B(surdo2='x.......x...x...',surdo1='....X.......X...',surdo3='..x...x...x...x.',tamborim='X..x..x..x.x..xx',caixa='ggmXggmXggmXggXX',hat='gmgXgmgXgmgXgmgX',agogo='X.......x.......',agogo_hi='...x.......x....')],
 'chorus':[B(surdo2='x.......x.......',surdo1='....X.......X...',surdo3='..x...x...x...x.',tamborim='Xggxggxggxgxggxg',caixa='XggXXggXXggXXggX',hat='gmgXgmgXgmgXgmgX',agogo='X..x....x..x....',agogo_hi='...x..x....x..x.'),
           B(surdo2='x.......x...x...',surdo1='....X.......X...',surdo3='......x...x..x..',tamborim='Xggxggxggxgxggxx',caixa='XggXXggXXggXXgXX',hat='gmgXgmgXgmgXgmgX',agogo='X..x....x.......',agogo_hi='...x..x....x..xx',repique='..............xx')],
 'fill':[B(surdo2='x.......x.......',surdo1='....X.......X...',repique='x..x..x..x.xxxxx',caixa='ggmXggmXmmmmXXXX',tamborim='X..x..x.........',hat='gmgXgmgXgmgXgmgX')]},
 'Bateria de escola a 132: marcacao no 2, resposta no 1, corte sincopado, teleco-teco do partido alto, caixa acentuando a 4a semicolcheia, chocalho continuo, agogo de dois sons, repique chamando sobre a marcacao.')
G('Samba','Pagode',96,'4/4',{'snare_ms':4,'jitter_ms':5},0.0,{
 'intro':[B(surdo2='x..x....x..x....',surdo1='....X.......X...',tamborim='..x...x...x...x.',hat='gmgXgmgXgmgXgmgX',caixa='..gX....g.gX....'),
          B(surdo2='x..x....x..x....',surdo1='....X.......X...',tamborim='X..x..x..x.x..x.',hat='gmgXgmgXgmgXgmgX',caixa='g.gX..gXg.gX..gX',repique='..............x.')],
 'verse':[B(surdo2='x..x....x..x....',surdo1='....X.......X...',tamborim='X..x..x..x.x..x.',hat='gmgXgmgXgmgXgmgX',caixa='g.gX..gXg.gX..gX'),
          B(surdo2='x..x....x..x..x.',surdo1='....X.......X...',tamborim='X..x..x..x.x..xx',hat='gmgXgmgXgmgXgmgX',caixa='g.gX..gXg.gX.ggX',repique='...........x..x.')],
 'chorus':[B(surdo2='x..x....x..x....',surdo1='....X.......X...',surdo3='......x.......x.',tamborim='X..x..x..x.x..x.',hat='gmgXgmgXgmgXgmgX',caixa='ggmXggmXggmXggmX',agogo='X.......x.......',agogo_hi='...x.......x....'),
           B(surdo2='x..x....x..x..x.',surdo1='....X.......X...',surdo3='..x...x...x...x.',tamborim='X..x..x..x.x..xx',hat='gmgXgmgXgmgXgmgX',caixa='ggmXggmXggmXggXX',agogo='X..x....x.......',agogo_hi='...x.......x..xx',repique='..............xx')],
 'fill':[B(surdo2='x..x....x.......',surdo1='....X.......X...',repique='x..x..x..x.xxxxx',tamborim='X..x..x.........',hat='gmgXgmgXgmgXgmgX',caixa='g.gX..gXmmmmXXXX')]},
 'Pagode de roda a 96: tanta com antecipacao na 4a semicolcheia (x..x), marcacao no 2, teleco-teco, pandeiro/chocalho continuo, caixa espaçada acentuando a 4a, repique de mao respondendo no fim da frase.')

# ---------------- JAZZ ----------------
G('Jazz','Jazz Swing',140,'4/4',{'snare_ms':4,'jitter_ms':5},0.38,{
 'intro':[B(ride='X...X..xX...X..x',hatfoot='....x.......x...'),
          B(ride='X...X..xX...X..x',hatfoot='....x.......x...',kick='g...g...g...g...',snare='......m.........')],
 'verse':[B(ride='X...X..xX...X..x',hatfoot='....x.......x...',kick='g...g...g...g...',snare='......m...g.....'),
          B(ride='X...X..xX...X..x',hatfoot='....x.......x...',kick='g...g...g...g...',snare='..m.........m...')],
 'chorus':[B(crash='X...............',ride='X...X..xX...X..x',hatfoot='....x.......x...',kick='m...g...m...g...',snare='....m.......m...'),
           B(ride='X...X..xX...X..x',hatfoot='....x.......x...',kick='m...g...m...g...',snare='......m.....m...')],
 'fill':[B(snare='m..m..m.m..m....',tom1='............x...',floor='..............x.',ride='X...X...........',hatfoot='....x.......x...')]},
 'Ride spang-a-lang com swing, pe de chimbal em 2 e 4, bumbo feathered, caixa comping esparsa.')
G('Jazz','Jazz Valsa',120,'3/4',{'snare_ms':4,'jitter_ms':5},0.36,{
 'intro':[B(ride='X...X..xX...',hatfoot='....x.......'),
          B(ride='X...X..xX...',hatfoot='....x.......',kick='g...........',snare='......m.....')],
 'verse':[B(ride='X...X..xX...',hatfoot='....x.......',kick='g...........',snare='......m.....'),
          B(ride='X...X..xX...',hatfoot='....x.......',kick='g.......g...',snare='..m.........')],
 'chorus':[B(crash='X...........',ride='X...X..xX...',hatfoot='....x.......',kick='m...........',snare='....m...m...'),
           B(ride='X...X..xX...',hatfoot='....x.......',kick='m.......m...',snare='......m...m.')],
 'fill':[B(snare='m..m..m.....',tom1='........x...',floor='..........x.',ride='X...........')]},
 'Valsa de jazz em 3/4 com o mesmo desenho de ride adaptado.')

# ---------------- FUNK ----------------
G('Funk','Funk Classico',98,'4/4',{'snare_ms':3,'jitter_ms':4},0.10,{
 'intro':[B(hat='XggxXggxXggxXggx',kick='X...............',snare='....X.......X...'),
          B(hat='XggxXggxXggxXggx',kick='X......x........',snare='....X.......X.g.')],
 'verse':[B(hat='XggxXggxXggxXggx',kick='X......x..x.....',snare='....X..g....X.g.'),
          B(hat='XggxXggxXggxXggx',kick='X......x..x...x.',snare='....X..g..g.X...',hatopen='..............x.')],
 'chorus':[B(crash='X...............',hatopen='X...x...X...x...',kick='X..x....X..x....',snare='....X.......X...'),
           B(hatopen='X...x...X...x...',kick='X..x....X..x..x.',snare='....X..g....X.g.')],
 'fill':[B(snare='X.g.X.g.m.m.XXXX',kick='X.......X.......',hat='x...x...x...x...')]},
 'Chimbal em semicolcheias com ghosts, bumbo sincopado, abertura de chimbal no fim da frase.')
G('Funk','Funk Linear',106,'4/4',{'snare_ms':2,'jitter_ms':4},0.06,{
 'intro':[B(kick='X...x...X...x...',hat='..x...x...x...x.',snare='....X.......X...'),
          B(kick='X...x...X...x...',hat='..x...x...x...x.',snare='....X.......X.g.')],
 'verse':[B(kick='X.....x...x.....',hat='..x...x...x...x.',snare='....X..g....X...'),
          B(kick='X.....x...x...x.',hat='..x...x...x...x.',snare='....X..g....X.g.')],
 'chorus':[B(crash='X...............',kick='X..x..x.X..x..x.',hat='X.x.X.x.X.x.X.x.',snare='....X.......X...'),
           B(kick='X..x..x.X..x..x.',hat='X.x.X.x.X.x.X.x.',snare='....X..g....X...',hatopen='..............x.')],
 'fill':[B(kick='X..x..x.........',snare='..x...x.x.x.XXXX',hat='x...............')]},
 'Padrao linear: bumbo, caixa e chimbal se intercalam sem dobrar, ghosts costuram.')

# ---------------- METAL ----------------
G('Metal','Metal Galope',160,'4/4',{'snare_ms':1,'jitter_ms':3},0.0,{
 'intro':[B(kick='X..xX...X..xX...',hat='x...x...x...x...',snare='....X.......X...'),
          B(kick='X..xX...X..xX...',hat='x...x...x...x...',snare='....X.......X...',crash='..............x.')],
 'verse':[B(hat='X.x.X.x.X.x.X.x.',kick='X..xX...X..xX...',snare='....X.......X...'),
          B(hat='X.x.X.x.X.x.X.x.',kick='X..xX...X..xX.x.',snare='....X.......X...')],
 'chorus':[B(crash='X...............',ride='X...X...X...X...',kick='xxxxxxxxxxxxxxxx',snare='....X.......X...'),
           B(ride='X...X...X...X...',kick='xxxxxxxxxxxxxxxx',snare='....X.......X...',crash='........x.......')],
 'fill':[B(snare='xxxxxxxx........',tom1='........xxxx....',floor='............xxxx',kick='X...............')]},
 'Galope de bumbo no verso, pedal duplo em semicolcheias continuas no refrao.')
G('Metal','Thrash Direto',190,'4/4',{'snare_ms':1,'jitter_ms':3},0.0,{
 'intro':[B(snare='mmmmmmmmmmmmmmmm',kick='X...............'),
          B(kick='x.x.x.x.x.x.x.x.',hat='x.x.x.x.x.x.x.x.',snare='....X.......X...')],
 'verse':[B(hat='X.x.X.x.X.x.X.x.',kick='x.x.x.x.x.x.x.x.',snare='....X.......X...'),
          B(hat='X.x.X.x.X.x.X.x.',kick='x.x.x.x.x.x.x.xx',snare='....X.......X...')],
 'chorus':[B(crash='X...............',ridebell='X.x.X.x.X.x.X.x.',kick='xxxxxxxxxxxxxxxx',snare='....X.......X...'),
           B(ridebell='X.x.X.x.X.x.X.x.',kick='xxxxxxxxxxxxxxxx',snare='....X.......X...',crash='X.......x.......')],
 'fill':[B(tom1='xxxx............',tom2='....xxxx........',floor='........xxxxxxxx',kick='x.x.x.x.........')]},
 'Thrash a 190: bumbo em colcheias, refrao em pedal duplo com sino do ride.')

# ---------------- PERCUSSAO ----------------
G('Percussão','Cajón Acústico',96,'4/4',{'snare_ms':4,'jitter_ms':5},0.06,{
 'intro':[B(cajon_bass='X.......x.......',cajon_tap='..g...g...g...g.'),
          B(cajon_bass='X.......x.......',cajon_slap='....X.......X...',cajon_tap='..g...g...g...g.')],
 'verse':[B(cajon_bass='X.....x.X.......',cajon_slap='....X.......X...',cajon_tap='..g...g...g...g.'),
          B(cajon_bass='X.....x.X.....x.',cajon_slap='....X.......X...',cajon_tap='..g...g...g...gg')],
 'chorus':[B(cajon_bass='X..x....X..x....',cajon_slap='....X.......X...',shaker='XxXxXxXxXxXxXxXx'),
           B(cajon_bass='X..x....X..x..x.',cajon_slap='....X..g....X...',shaker='XxXxXxXxXxXxXxXx')],
 'fill':[B(cajon_slap='m.m.x.x.XXXX....',cajon_bass='X.......X.......',cajon_tap='............gggg')]},
 'Cajon: grave no 1 e antecipacoes, slap em 2 e 4, dedos em ghost; shaker no refrao.')
G('Percussão','Bobobo Ensemble',88,'4/4',{'snare_ms':3,'jitter_ms':6},0.08,{
 'intro':[B(bobobo_bass='X.......X.......',bobobo_tenor='..x...x...x...x.'),
          B(bobobo_bass='X.......X.......',bobobo_tenor='..x...x...x...x.',bobobo_tenor2='....x.......x...')],
 'verse':[B(bobobo_bass='X.....x.X.......',bobobo_tenor='..x...x...x...x.',bobobo_tenor2='....x.......x.x.'),
          B(bobobo_bass='X.....x.X.....x.',bobobo_tenor='..x...x...x...x.',bobobo_tenor2='....x.......x.x.')],
 'chorus':[B(bobobo_bass='X..x....X..x....',bobobo_tenor='x.x.x.x.x.x.x.x.',bobobo_tenor2='....X.......X...',shaker='XxXxXxXxXxXxXxXx'),
           B(bobobo_bass='X..x....X..x..x.',bobobo_tenor='x.x.x.x.x.x.x.x.',bobobo_tenor2='....X.......X.x.',shaker='XxXxXxXxXxXxXxXx')],
 'fill':[B(bobobo_tenor='x.x.x.x.x.x.....',bobobo_tenor2='............x.x.',bobobo_bass='X.......X.......')]},
 'Tambores bobobo: grave marca, tenores conversam em contratempo.')

# ---------------- eventos ----------------
STEPS = {'4/4':16,'3/4':12,'6/8':12}
def build_events(gr):
    steps = STEPS[gr['meter']]
    spb = 60.0/gr['bpm']                 # seg por seminima
    step_dur = spb/4 if gr['meter'] in ('4/4','3/4') else spb/3  # 6/8: bpm = seminima pontuada
    rng = random.Random(gr['style']+gr['name'])
    seq = [('intro',gr['sections']['intro']),('verse',gr['sections']['verse']),
           ('chorus',gr['sections']['chorus']),('fill',gr['sections']['fill'])]
    # compasso de resolucao: 1o compasso do verso + crash/bumbo no 1 (exceto bossa/percussao/jazz: so a peca grave do estilo)
    resolve = dict(gr['sections']['verse'][0])
    if gr['style'] in ('Rock','Pop','Worship','Funk','Metal','Samba'):
        resolve = dict(resolve); resolve['crash'] = 'X'+'.'*(steps-1)
    seq.append(('resolve',[resolve]))
    events, bar_no, t0 = [], 0, 0.25
    sec_ranges = {}
    for sec, bars in seq:
        start = bar_no
        for bar in bars:
            for piece, grid in bar.items():
                assert len(grid)==steps, (gr['name'],sec,piece,grid)
                for i,ch in enumerate(grid):
                    if ch=='.': continue
                    t = t0 + (bar_no*steps+i)*step_dur
                    if gr['swing'] and i%4==2: t += gr['swing']*step_dur*2*0.5
                    if piece in ('snare','caixa','cajon_slap'): t += gr['feel']['snare_ms']/1000
                    jit = gr['feel']['jitter_ms']/1000
                    if i%4==0: jit*=0.4
                    t += rng.uniform(-jit,jit)
                    vel = VEL[ch]*rng.uniform(0.94,1.03)
                    events.append(dict(section=sec,bar=bar_no+1,step=i,piece=piece,
                        midi_note=GM[piece],velocity=round(min(vel,1.0),3),
                        time_sec=round(t,4)))
            bar_no+=1
        sec_ranges[sec]=[start+1,bar_no]
    events.sort(key=lambda e:e['time_sec'])
    dur = t0 + bar_no*steps*step_dur + 2.5
    return events, sec_ranges, dur, step_dur

# ---------------- MIDI ----------------
def vlq(n):
    b=[n&0x7f]; n>>=7
    while n: b.append((n&0x7f)|0x80); n>>=7
    return bytes(reversed(b))
def write_midi(path, gr, events):
    ppq=480; step_ticks=ppq//4 if gr['meter']!='6/8' else ppq//2
    msgs=[]
    us=int(60_000_000/(gr['bpm']*1.5 if gr['meter']=='6/8' else gr['bpm']))
    msgs.append((0,b'\xff\x51\x03'+us.to_bytes(3,'big')))
    num,den=map(int,gr['meter'].split('/'))
    msgs.append((0,bytes([0xff,0x58,4,num,int(math.log2(den)),24,8])))
    for e in events:
        tick=int(round((e['bar']-1)*STEPS[gr['meter']]*step_ticks + e['step']*step_ticks))
        v=max(1,min(127,int(e['velocity']*127)))
        msgs.append((tick,bytes([0x99,e['midi_note'],v])))
        msgs.append((tick+step_ticks//2,bytes([0x89,e['midi_note'],0])))
    msgs.sort(key=lambda m:m[0])
    track=b''; last=0
    for tick,data in msgs:
        track+=vlq(tick-last)+data; last=tick
    track+=vlq(0)+b'\xff\x2f\x00'
    with open(path,'wb') as f:
        f.write(b'MThd'+struct.pack('>IHHH',6,0,1,ppq))
        f.write(b'MTrk'+struct.pack('>I',len(track))+track)

# ---------------- samples / render ----------------
def load_wav(path):
    w=wave.open(path); n,fr,ch,sw=w.getnframes(),w.getframerate(),w.getnchannels(),w.getsampwidth()
    raw=w.readframes(n); w.close()
    a=np.frombuffer(raw,dtype=np.int16).astype(np.float64)/32768.0
    if ch==2: a=a.reshape(-1,2).mean(1)
    if fr!=SR:
        idx=np.linspace(0,len(a)-1,int(len(a)*SR/fr)); a=np.interp(idx,np.arange(len(a)),a)
    return a
D='/tmp/drskit/wav/'
def mix(parts):  # parts: (arquivo, ganho, pan -1..1)
    L=max(len(load_wav(D+p[0]+'.wav')) for p in parts)
    out=np.zeros((L,2))
    for name,g,pan in parts:
        a=load_wav(D+name+'.wav')*g
        out[:len(a),0]+=a*math.sqrt((1-pan)/2*2)/1.414*1.414
        out[:len(a),1]+=a*math.sqrt((1+pan)/2*2)/1.414*1.414
    return out
def piece_samples():
    P={}
    for lvl in ('hi','lo'):
        P[('kick',lvl)]=mix([(f'kick_{lvl}_Kdrum_front',1.0,0),(f'kick_{lvl}_Kdrum_back',0.7,0),
                             (f'kick_{lvl}_OHL',0.35,-0.6),(f'kick_{lvl}_OHR',0.35,0.6)])
        P[('snare',lvl)]=mix([(f'snare_{lvl}_Snare_top',1.0,-0.15),(f'snare_{lvl}_Snare_bottom',0.55,-0.15),
                              (f'snare_{lvl}_OHL',0.4,-0.6),(f'snare_{lvl}_OHR',0.4,0.6)])
        P[('hat',lvl)]=mix([(f'hat_{lvl}_Hihat',1.0,-0.45),(f'hat_{lvl}_OHL',0.4,-0.7),(f'hat_{lvl}_OHR',0.3,0.7)])
        P[('hatopen',lvl)]=mix([(f'hatopen_{lvl}_Hihat',1.0,-0.45),(f'hatopen_{lvl}_OHL',0.4,-0.7),(f'hatopen_{lvl}_OHR',0.3,0.7)])
        P[('ride',lvl)]=mix([(f'ride_{lvl}_Ride',1.0,0.45),(f'ride_{lvl}_OHL',0.35,-0.7),(f'ride_{lvl}_OHR',0.45,0.7)])
        P[('crash',lvl)]=mix([(f'crash_{lvl}_OHL',1.0,-0.55),(f'crash_{lvl}_OHR',0.8,0.55)])
        P[('tom1',lvl)]=mix([(f'tom1_{lvl}_Tom1',1.0,-0.25),(f'tom1_{lvl}_OHL',0.35,-0.6),(f'tom1_{lvl}_OHR',0.35,0.6)])
        P[('floor',lvl)]=mix([(f'tom3_{lvl}_Tom3',1.0,0.35),(f'tom3_{lvl}_OHL',0.35,-0.6),(f'tom3_{lvl}_OHR',0.35,0.6)])
    # derivados nomeados (limitacao: set seletivo sem rim/tom2/sino/percussao brasileira)
    def trunc(a,sec,fade=0.03):
        n=int(sec*SR); b=a[:n].copy(); f=int(fade*SR)
        if len(b)>f: b[-f:]*=np.linspace(1,0,f)[:,None]
        return b
    def pitch(a,ratio):
        idx=np.arange(0,len(a),ratio); return np.stack([np.interp(idx,np.arange(len(a)),a[:,c]) for c in (0,1)],1)
    for lvl in ('hi','lo'):
        P[('rim',lvl)]=trunc(P[('snare','lo')],0.18)*1.1
        P[('clap',lvl)]=trunc(P[('snare',lvl)],0.22)*0.9
        P[('tom2',lvl)]=pitch(P[('tom1',lvl)],0.89)
        P[('ridebell',lvl)]=trunc(P[('ride',lvl)],0.5)*1.15
        P[('hatfoot',lvl)]=trunc(P[('hat','lo')],0.09)*0.9
        P[('surdo1',lvl)]=pitch(P[('floor',lvl)],0.82)*1.1
        P[('surdo2',lvl)]=pitch(P[('floor',lvl)],0.74)*0.95
        P[('tamborim',lvl)]=trunc(pitch(P[('rim',lvl)],1.35),0.12)*0.8
        P[('shaker',lvl)]=trunc(P[('hat','lo')],0.07)*0.55
        P[('agogo',lvl)]=trunc(pitch(P[('ride',lvl)],1.5),0.28)*0.7
        P[('caixa',lvl)]=P[('snare',lvl)]
        P[('repique',lvl)]=pitch(P[('tom1',lvl)],1.18)
    # percussao real Gogodze Vol I (CC0)
    GDIR='/tmp/gogodze/vol1/'
    def mono(path,pan,gain=1.0):
        a=load_wav(path); pk=np.abs(a).max() or 1; a=a/pk*gain
        return np.stack([a*math.sqrt(1-pan),a*math.sqrt(1+pan)],1)
    P[('cajon_bass','hi')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl1_vl3_rr1_dyn.wav',0,0.95)
    P[('cajon_bass','lo')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl1_vl2_rr1_dyn.wav',0,0.8)
    P[('cajon_slap','hi')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl3_vl3_rr1_dyn.wav',-0.1,0.85)
    P[('cajon_slap','lo')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl3_vl2_rr1_dyn.wav',-0.1,0.7)
    P[('cajon_tap','hi')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl5_vl3_rr1_dyn.wav',0.15,0.5)
    P[('cajon_tap','lo')]=mono(GDIR+'Samples_cajon_dyn_cajon_sl5_vl2_rr1_dyn.wav',0.15,0.45)
    P[('bobobo_bass','hi')]=mono(GDIR+'Samples_bobobo_bobobo_bass_vl3_rr1.wav',-0.2,0.95)
    P[('bobobo_bass','lo')]=mono(GDIR+'Samples_bobobo_bobobo_bass_vl2_rr1.wav',-0.2,0.8)
    P[('bobobo_tenor','hi')]=mono(GDIR+'Samples_bobobo_bobobo_tenor_l_vl3_rr1.wav',0.25,0.85)
    P[('bobobo_tenor','lo')]=mono(GDIR+'Samples_bobobo_bobobo_tenor_l_vl2_rr1.wav',0.25,0.7)
    P[('bobobo_tenor2','hi')]=mono(GDIR+'Samples_bobobo_bobobo_tenor_s_vl3_rr1.wav',0.45,0.85)
    P[('bobobo_tenor2','lo')]=mono(GDIR+'Samples_bobobo_bobobo_tenor_s_vl2_rr1.wav',0.45,0.7)
    return P
GAIN={'kick':0.95,'snare':0.85,'rim':0.6,'hat':0.42,'hatopen':0.42,'hatfoot':0.4,'ride':0.5,
 'ridebell':0.5,'crash':0.65,'tom1':0.85,'tom2':0.85,'floor':0.9,'clap':0.6,'surdo1':1.0,
 'surdo2':0.9,'tamborim':0.55,'shaker':0.5,'agogo':0.55,'caixa':0.7,'repique':0.8}
def render(events,dur,P):
    out=np.zeros((int(dur*SR),2))
    for e in events:
        lvl='hi' if e['velocity']>=0.55 else 'lo'
        s=P[(e['piece'],lvl)]; g=GAIN.get(e['piece'],0.9)*(0.35+0.65*e['velocity'])
        i=int(e['time_sec']*SR); n=min(len(s),len(out)-i)
        if n>0: out[i:i+n]+=s[:n]*g
    pk=np.abs(out).max()
    if pk>0: out*=10**(-1/20)/pk
    return out
def write_wav(path,a):
    pcm=(np.clip(a,-1,1)*32767).astype(np.int16)
    w=wave.open(path,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes()); w.close()

SLUG={'Rock':'rock','Pop':'pop','Worship':'worship','Bossa Nova':'bossa-nova','Samba':'samba',
      'Jazz':'jazz','Funk':'funk','Metal':'metal','Percussão':'percussao'}
def slug(s):
    import unicodedata,re
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')

if __name__=='__main__':
    gdir=os.path.expanduser('~/workspace/opendrums/grooves')
    ddir=os.path.expanduser('~/workspace/opendrums/demos/grooves')
    os.makedirs(gdir,exist_ok=True); os.makedirs(ddir,exist_ok=True)
    P=piece_samples(); index=[]; combined=[]
    for n,gr in enumerate(GROOVES,1):
        events,ranges,dur,sd=build_events(gr)
        base=f"{n:02d}-{SLUG[gr['style']]}-{slug(gr['name']).removeprefix(SLUG[gr['style']]+'-').removeprefix('bossa-')}"
        doc=dict(name=gr['name'],style=gr['style'],bpm=gr['bpm'],meter=gr['meter'],
                 swing=gr['swing'],feel=gr['feel'],note=gr['note'],
                 sections=ranges,section_order=['intro','verse','chorus','fill','resolve'],
                 demo_structure='intro 2 compassos, verso 2, refrao 2, virada 1, resolucao 1 (verso com crash no 1 quando o estilo pede)',
                 events=events)
        json.dump(doc,open(os.path.join(gdir,base+'.json'),'w'),ensure_ascii=False,indent=1)
        write_midi(os.path.join(gdir,base+'.mid'),gr,events)
        audio=render(events,dur,P); write_wav(os.path.join(ddir,base+'.wav'),audio)
        combined.append(audio); combined.append(np.zeros((SR,2)))
        index.append(dict(file=base,style=gr['style'],name=gr['name'],bpm=gr['bpm'],
                          meter=gr['meter'],seconds=round(dur,1),events=len(events),note=gr['note']))
        print(base,gr['bpm'],'bpm',round(dur,1),'s',len(events),'eventos')
    write_wav(os.path.join(ddir,'00-todos-os-grooves.wav'),np.concatenate(combined))
    json.dump(index,open(os.path.join(gdir,'index.json'),'w'),ensure_ascii=False,indent=1)
    print('total',len(index),'grooves')
