# OTTO — leitor/conversor DrumGizmo (Metal + Garage)

Frente OTTO, 28/12/2026. Kits: Metal (CrocellKit 1.1) e Garage
(ShittyKit 1.2), ambos CC-BY 4.0, WAV multicanal + XML da wiki
oficial do DrumGizmo. Nada publicado/push; nada baixado é executado
(só WAV/XML/texto lidos).

## Arquivos
- `drumgizmo_reader.py` — leitor reutilizável: kit XML (canais,
  instrumentos, `channelmap main="true"` = canais principais/bleed
  control da fonte) + XML de instrumento nos dois formatos:
  novo DGEdit (`<sample power=...>`, sem grupos de velocity) e
  antigo (`<velocities>` grupos fixos). `filechannel` (1-based) diz
  o canal dentro do WAV multicanal — no CrocellKit a ordem no WAV é
  alfabética por nome de canal, NÃO a ordem do kit XML.
- `converter_otto.py` — split multicanal → stems FLAC por mic
  (channelmap bit-exato; única aritmética: decode M/S do ShittyKit),
  medições por stem, camadas, calibração de ganhos método Studio
  (só `gain_db`, áudio intocado), pack + variante `-sem-bleed` por
  hardlinks locais, `manifest.sha256`, `relatorio-conversao.json`.
- `configs_otto.py` — mapeamentos manuais por kit (instrumento →
  peça/articulação, canal → stem/role, slots/strips, NOTICE).

## Uso
```sh
# baixar (URL extraída do href da wiki, nunca chutada) e extrair
curl -L -C - -o fontes/garage-kit/ShittyKit1_2.zip \
  https://drumgizmo.org/kits/ShittyKit/ShittyKit1_2.zip
md5sum fontes/garage-kit/ShittyKit1_2.zip   # conferir com a wiki
unzip -q fontes/garage-kit/ShittyKit1_2.zip -d fontes/garage-kit/extraido

python3 conversao/kits/otto/converter_otto.py garage --jobs 2
python3 conversao/validar_pack.py packs/garage-kit
python3 conversao/validar_pack.py packs/garage-kit-sem-bleed
```

## Reuso no Extreme (Aasimonster2) — para Luzia
1. `read_kit(fonte, fonte/'Aasimonster2_full.xml')` (conferir nome
   real do XML full no zip) devolve canais/instrumentos/samples com
   `power` e `filechannel`, igual ao CrocellKit.
2. Copiar o bloco `METAL` de `configs_otto.py` e trocar: canais
   (14 mics + triggers), instrumentos → peças, slots. **Excluir os
   canais de trigger e do módulo Alesis DM5** (sample de terceiro,
   licença não é a do kit — inventário §8): no `channel_map`, não
   declarar esses canais; o `stem_plan` só emite canais declarados.
   Atenção: `build_pack` confere `main_channels` contra o close
   próprio e avisa divergência — trigger/DM5 fora do mapa geram
   aviso se forem `main` na fonte; tratar como esperado e registrar.
3. Camadas: `layers_from_power` (1 sample = 1 camada, velocity por
   `127*sqrt(power/power_max)`, merge só onde a fronteira colapsa).
   Sem redução automática; números p/ Gabriel decidir.
4. Calibração: alvos por família e mapa de mic do Studio já estão
   em `converter_otto.py` (`TARGETS`, `PANS`); ajustar `stem_gain_db`
   do config se o balanceamento da fonte pedir.
5. Auditar golpes duplos de timing (ambiência/bumbo) citados na
   wiki do Aasimonster — não feito aqui, é específico do Extreme.
