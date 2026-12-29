# Garage Kit (ShittyKit 1.2) — relatório de conversão OTTO
28/12/2026 · Nada publicado/push. Pack local p/ Gabriel julgar.

## Fonte e licença (reconfirmado)
- Wiki oficial `kits:shittykit`; URL do zip extraída do href da página
  (sem chutar): https://drumgizmo.org/kits/ShittyKit/ShittyKit1_2.zip
- Download resumível `curl -C -` p/ `fontes/garage-kit/` (1 queda a 98%,
  retomado); **md5 confere com a wiki**: `cbab008a3a4413c6e85b1439d36fe63f`,
  369.655.148 bytes. Nada do zip foi executado; só WAV/XML/texto lidos.
- Licença: wiki — "The ShittyKit drumkit source files are released under
  the Attribution 4.0 International license"; `licence.html` no zip —
  "Shittykit for drumgizmo by Herr Doktor Sardonicus is licensed under a
  Creative Commons Attribution 4.0 International License."
  Atribuição: **Herr Doktor Sardonicus** (forma do licence.html;
  assinatura do readme: "Great Masta Doktor Sardonicus").
- **Pedidos extras do autor** (`readmefirst.txt`, literal — são pedidos
  do autor, NÃO termos da CC-BY 4.0; também no NOTICE do pack):
  > "Feel free to use this kit and redistribute it. You'll just have to
  > let as is the files in the archive. If you wanna modify the kit,
  > feel free to do so, BUT you have to:
  > -Leave the original file(s) unchanged and add a copy of your modified file(s)
  > -describe your modification(s) in this file you're reading WITHOUT deleting what's yet in it
  > -Let me eventually know what you've changed. I'll be happy to hear about it.
  > On top of this, if you make a nki, sfz, blabla bank, you MUST leave
  > the original and unmodified .wav and xml drumgizmo files with your archive."
  **Nada redistribuir antes de Gabriel decidir** originais no instalador
  × link p/ a fonte (decisão registrada no inventário §11/NOTICE §4).

## Conversão
- Leitor: `conversao/kits/otto/drumgizmo_reader.py` (reutilizável,
  ver README da pasta p/ Luzia/Extreme); conversor
  `converter_otto.py garage --jobs 2`; mapeamento manual em
  `configs_otto.py` (GARAGE).
- 139 WAVs 8 canais 44,1 kHz/24 bits → stems FLAC por mic, nativo,
  **sem normalização/EQ/resample/trim**. Mono/estéreo bit-exatos
  (channelmap; amostra de 12 stems conferida por PCM, 12/12 exatos).
- Sala M/S não processada **decodificada**: L=(M+S)/2, R=(M−S)/2,
  Room-L como Mid e Room-R como Side (ordem EM800→RB500 do readme;
  inferência registrada — se invertido, o efeito é só a polaridade do
  R; erro máx. de arredondamento 0,5 LSB de 24 bits). Gabriel julga
  de ouvido; alternativa Mid/Side exposto fica registrada.
- Grupos fixos de velocity da fonte mapeados sem reamostrar;
  HH-pdl tem buraco 0,3–0,5 na fonte, preenchido estendendo a camada
  anterior (1–38, 39–89, 90–127).
- Bleed = close das outras peças (main=false na fonte). Variante
  `packs/garage-kit-sem-bleed` com **hardlinks locais declarados**
  (mesmos inodes; kit.json próprio sem stems bleed).

## Números medidos
| | com bleed | sem bleed |
|---|---|---|
| peças / articulações / camadas / takes | 8 / 16 / 111 / 139 | idem |
| stems | 834 | 346 |
| áudio FLAC | 216.841.415 B (~217 MB) | 120.457.831 B (~120 MB) |
| RAM float32 (tudo) | 723,5 MB | 395,2 MB |
| RAM int16 (tudo) | 361,7 MB | 197,6 MB |

Camadas/RR reais: maioria 8 camadas × 1 RR; chimbal fechado/aberto e
ride 8×2 RR; ride-bell 4×2; crash2 e sidestick 4×1; pedal 3×1.
Validação independente OK nos dois packs (estrutura, FLACs,
alinhamento, sha256). Tempo de conversão ~2 min (jobs=2).

## Calibração de ganhos (método Studio, só gain_db; áudio intocado)
Mapa de mic: close 0 · overhead 0 · room −8 · bleed −18.
Balanceamento medido nos takes do topo: close ~−2 dBFS, OH −9..−17,
sala decodificada −5..−7 (sala quente). **Diverge dos +16/+17 dB da
demo** (aquele era o mix da demo; aplicar +11/+15 aqui estourou todos
os gains no teto −12 — medido e descartado). Ganho de balanceamento
está no gain_db (calibração/preset), não no arquivo.

| peça | gain dB | pico topo unity → com mapa → calibrado | alvo |
|---|---|---|---|
| kick | −6,52 | −4,34 → −4,48 → −11,0 | −11,0 |
| snare | −5,12 | −1,99 → −5,38 → −10,5 | −10,5 |
| tom1 | −7,93 | −2,14 → −4,07 → −12,0 | −12,0 |
| floor2 | −7,10 | −1,69 → −3,90 → −11,0 | −11,0 |
| hihat | +6,42 | −16,40 → −22,42 → −16,0 | −16,0 |
| crash1 | +3,54 | −12,62 → −16,04 → −12,5 | −12,5 |
| crash2 | +1,72 | −9,25 → −15,22 → −13,5 | −13,5 |
| ride | +0,33 | −14,80 → −15,33 → −15,0 | −15,0 |

Trims de articulação: hit-left −1,69 · hard-left +4,33 ·
sidestick +15,87 (perto do teto +16; nasce ~18 dB abaixo) ·
tom left −3,70 · floor left −0,12 · hihat open −1,51 · pedal +7,62 ·
ride bell +5,55. **Pior caso** (kick+snare+hihat aberto+crash1+floor2
vel127 juntos, soma real): **−6,47 dBFS** calibrado (unity: +1,96).

## Auto-conferência Tito/Severa
- Tito (completude/números): 16 instrumentos da fonte = 16
  articulações mapeadas, nenhum fora; 139 samples = 139 takes;
  md5, contagens e tamanhos medidos, não estimados; sem-bleed
  validado à parte. Tamanhos reais só onde a fonte dá (bumbo 18",
  caixa 14×5, tom 12", surdo 14"); pratos sem medida = null.
- Severa (caráter/licença): nenhum processamento no áudio além do
  decode M/S declarado; bleed preservado e removível; pedidos do
  autor literais e separados da licença; redistribuição bloqueada
  até decisão de Gabriel. Ressalvas p/ ouvido dele: ordem Mid/Side,
  balanceamento OH/sala divergente da demo, sidestick no teto de trim.
