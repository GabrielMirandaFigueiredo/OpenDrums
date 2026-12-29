# Decisão RAM e bleed — preparada p/ Gabriel (28/12/2026 21:00 -03)

Números reais de `CONVERSAO-KITS.md`, `CONVERSAO-PILOTO.md` (Studio) e
`CONVERSAO-PERCUSSAO.md`. Painel: `painel-decisao-ram-bleed.png`.

## Fatos que decidem

- Download de tudo: **≈9,3 GB com bleed / ≈6,5 GB sem bleed**
  (11 kits + percussão + Frankensnare + Hat completo).
- RAM carregando 1 kit inteiro em float32: Studio 2.414/922 MB (c/s bleed),
  Metal **8.913/3.471 MB**, Rusty 4.974/4.817, Unruly 4.409, Naked 3.851,
  Jazz 3.292/2.695, Brushes 3.623 (750 só dry padrão), Extreme 2.782/940,
  Arena 1.426/461, Vintage 732/548, Garage 724/395, percussão 252 MB.
  Multiplica por instância do plugin na DAW.
- Unruly, Brushes e Naked: fonte sem stems bleed — variantes idênticas,
  decisão de bleed não os afeta.
- int16 = metade da RAM float32 (ex. Studio c/ bleed 1.207 MB medido),
  mas Metal c/ bleed ainda ≈4,5 GB e perde o 24-bit da fonte
  (piso de ruído ≈ −96 dB; caudas/reverb são onde isso pode aparecer).
- Streaming com preload do ataque: RAM **estimada** ~150–400 MB/kit
  (preload ~300 ms/stem + cache; validar em protótipo), qualidade
  idêntica (FLAC lossless decodificado em tempo real), latência zero no
  ataque porque ele já está na memória; cauda vem do disco em thread
  separada. Risco: disco lento/HDD — mitigado por preload maior + cache
  e pela opção de carregar tudo na RAM. Esforço: ~1 ciclo de motor
  (Ciro), maior que int16/float32, que são quase grátis de implementar.

## Opções

- **Bleed A** padrão com bleed: realismo máximo, download pesado.
- **Bleed B** padrão sem bleed: leve, som mais limpo/controlado.
- **Bleed C** escolha na página por kit (seletor já aprovado por Gabriel),
  padrão sem bleed marcado; com bleed é opt-in kit a kit. Packs das duas
  variantes já existem e estão validados — custo é hospedar os dois.
- **RAM 1** tudo float32: simples, inviável nos kits pesados.
- **RAM 2** tudo int16: meio-termo que não resolve o Metal e perde 24-bit.
- **RAM 3** streaming + preload, com opção "carregar tudo na RAM" nas
  Settings para quem tem memória sobrando.

## Recomendação do Zico: Bleed C + RAM 3

Studio incluso no instalador sem bleed (318 MB em vez de 762 MB), com
bleed como download opcional do mesmo kit; página mantém a escolha por
kit com total atualizado (já aprovada); motor em streaming torna a RAM
quase independente do bleed, então a escolha do usuário vira só
download/disco × realismo, sem punição de memória. int16 descartado:
não resolve o pior caso e ainda degrada a fonte.
