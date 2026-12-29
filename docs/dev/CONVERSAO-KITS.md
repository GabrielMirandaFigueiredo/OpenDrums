# Conversão dos 10 kits restantes + bibliotecas — 28/12/2026

Ordem de Gabriel 17:11 -03, coordenação Zico. Nada publicado/push.
Autorizações após aviso de risco de execução, registradas nos relatórios:
Brushes/Frankensnare/Hat 18:06, Jazz/Vintage 18:30, Unruly 19:12 -03.
Studio Kit já existia (CONVERSAO-PILOTO.md, 762 MB c/ bleed, 318 MB sem).

## Resultado por kit (pack com bleed / sem bleed, RAM float32 kit inteiro)

| Kit | Dono | Licença reconfirmada | Pack c/ bleed | Pack s/ bleed | RAM f32 c/ | RAM f32 s/ | Pior caso vel127 calibrado |
|---|---|---|---:|---:|---:|---:|---:|
| Arena (Muldjord) | Ciro | CC-BY 4.0 | 333,0 MB | 147,4 MB | 1.426 MB | 461 MB | −3,00 dBFS |
| Jazz (Virtuosity) | Ciro | CC0 1.0 | 1.048,2 MB | 894,2 MB | 3.292 MB | 2.695 MB | −5,05 dBFS |
| Rusty (Big Rusty) | Dora | CC0 1.0 | 660,1 MB | 639,3 MB | 4.974 MB | 4.817 MB | −8,13 dBFS |
| Unruly | Dora | CC0 1.0 | 571,8 MB | 571,8 MB* | 4.409 MB | 4.409 MB | −0,85 dBFS |
| Vintage (Gogodze II) | Dora | CC0 1.0 | 80,7 MB | 62,1 MB | 732 MB | 548 MB | −3,75 dBFS |
| Brushes (Swirly) | Vera | CC0 1.0 | 515,7 MB | 515,7 MB* | 3.623 MB† | 3.623 MB† | −2,44 dBFS |
| Naked (Wilkinson) | Vera | CC-BY 4.0 | 1.289,2 MB | 1.289,2 MB* | 3.851 MB | 3.851 MB | −3,34 dBFS |
| Metal (Crocell) | Otto | CC-BY 4.0 | 2.214 MB | 884 MB | 8.913 MB | 3.471 MB | −4,98 dBFS |
| Garage (ShittyKit) | Otto | CC-BY 4.0 | 216,8 MB | 120,5 MB | 724 MB | 395 MB | −6,47 dBFS |
| Extreme (Aasimonster) | Luzia | CC-BY 4.0 | 884,0 MB | 318,5 MB | 2.782 MB | 940 MB | −3,97 dBFS |
| **Total 10 kits** | | | **7.813,5 MB** | **5.442,7 MB** | — | — | |

\* Fonte sem stems bleed: variante sem bleed = mesmo conteúdo (hardlinks
locais declarados). † Brushes: 750 MB de RAM só no default dry; wet/wetter
opcionais desligados somam o resto. RAM é kit inteiro em memória, um kit
por vez; streaming/int16/camadas sob demanda reduzem — decisão de motor.

Bibliotecas: **Frankensnare** 302,8 MB (CC0, 17 itens trocáveis + extras,
RAM f32 1.859 MB biblioteca inteira) e **Hat With The Phat** 343,1 MB com
conjunto pitch-shifted "down" / ~206,5 MB sem (CC0 release atual; RAM f32
1.305 MB). Total bibliotecas 645,9 MB.

Com Studio (762/318 MB) e percussão (54,9 MB): **11 kits + percussão +
bibliotecas ≈ 9.276 MB com bleed / 6.471 MB sem bleed** (Hat completo).

## Regras cumpridas em todos

- Fonte oficial, licença reconfirmada no arquivo baixado, cópia no pack,
  NOTICE com atribuição/modificações; "Drum samples provided by
  DrumGizmo.org" onde exigido. Nenhum código baixado executado.
- Sem normalização/EQ/resample/trim; SR/bit depth nativos (WAV float32
  DrumGizmo → FLAC 24-bit, quantização ≤1 LSB medida). Nenhum mic inventado.
- Validação OK nos packs e variantes; calibração de ganhos método Studio
  só em `gain_db` no kit.json, áudio intocado, manifest atualizado.
- Exclusões: trigger Arena/Metal/Extreme, **DM5 do Extreme**, samples com
  bug 3-RideL/1-HihatOpen do Arena. Fase snare-bottom Arena invertida.
- ShittyKit: pedidos extras do autor registrados literalmente, não são
  termos da CC-BY; **nada redistribuir antes de Gabriel decidir**
  originais no instalador × link.
- Vintage sem crash/ride próprios; proposta registrada (principal Unruly
  crash 16"/ride 20"), nada embutido sem Gabriel julgar.

## Decisões pendentes de Gabriel

1. Bleed × instalador: 7,8 GB × 5,4 GB nos 10 kits (download por kit já
   decidido p/ expansões; bleed dentro de cada kit segue aberto).
2. Redução de camadas/RAM: Metal (8,9 GB RAM c/ bleed), Rusty/Unruly
   (~4,4–5,0 GB), Naked/Jazz/Brushes (~3,3–3,9 GB) — streaming, int16,
   camadas/mics opcionais sob demanda ou redução, com números acima.
3. Jazz completo × recorte kick/snare/overhead (~416 MB c/ bleed).
4. Hat enxuto (~206,5 MB) × completo com down (343,1 MB).
5. Pratos do Vintage: Unruly 16"/20" (principal) × Rusty sizzle × Swirly.
6. ShittyKit: originais no instalador × link p/ fonte.
7. Ouvido: tetos de trim (Arena ride, Metal splash/crash3, Garage
   sidestick, Hat ruídos de pedal), M/S do Garage, openness propostas,
   candidatos a golpe duplo do Extreme, margem curta do Unruly.

Relatórios por kit em `conversao/relatorios/<kit>.md` + `.json`;
scripts por dono em `conversao/kits/<dono>/`; packs em `packs/<kit>` e
`packs/<kit>-sem-bleed`.
