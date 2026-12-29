# Checklist antecipado de fontes, licenças e autorizações

Regra (Zico, 28/12/2026 19:56 -03): **antes** de baixar qualquer lote novo,
listar todas as fontes do lote, reconfirmar licença na fonte oficial e
perguntar a Gabriel **uma vez, em bloco**, sobre processar fontes que possam
ser sinalizadas na verificação de risco de execução. Nunca mais uma fonte
por vez no meio da conversão — foi o gargalo serial do dia: percussão
16:53→16:55, Brushes/Frankensnare/Hat até 18:06, Jazz/Vintage 18:30,
Unruly 19:12, cada espera com frente parada.

## Estado das fontes atuais (28/12, 19:56 -03)

Todas baixadas em `fontes/` e autorizadas nominalmente por Gabriel após
aviso de risco, quando sinalizadas:

| Fonte | Kit | Autorização |
|---|---|---|
| DrumGizmo.DRSKit (sfzinstruments) | Studio | 03:24, após pesquisa sem relatos |
| MuldjordKit (sfzinstruments) | Arena | lote de conversão 17:11 |
| Big Rusty / Unruly / Swirly / Gogodze II / Frankensnare / Hat | Rusty, Unruly, Brushes, Vintage, bibliotecas | 18:06 (Brushes/Frankensnare/Hat), 18:30 (Vintage), 19:12 (Unruly) |
| Virtuosity Drums | Jazz | 18:30 |
| Naked Drums | Naked | lote 17:11 |
| CrocellKit / Aasimonster2 / ShittyKit (DrumGizmo) | Metal, Extreme, Garage | lote 17:11; DM5 e triggers excluídos |
| VCSL + FreePats | Percussão | 16:55 |
| Gogodze Vol I + Sommerhack | Percussão (bibliotecas) | lista aprovada 01:53 |

Pré-busca: nenhuma fonte autorizada falta baixar para os packs restantes
(Jazz, Naked, Frankensnare, Hat já estão em `fontes/`); o gargalo agora é
conversão/validação, não download nem autorização.

## Para o próximo lote

1. Tabela fonte → kit → licença SPDX → URL oficial → tamanho.
2. Pergunta única a Gabriel cobrindo o lote inteiro.
3. Download em estágio `download` do `pipeline.py` (máx. 2), conversão só
   depois do download completo daquela fonte, validação em paralelo à
   conversão seguinte.
4. LICENSE guardado no pack; NOTICE atualizado no mesmo passo, não depois.
