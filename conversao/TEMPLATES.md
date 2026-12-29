# Templates de conversor — reaproveitar, não recriar

Auditoria 28/12/2026 19:56 -03: cinco variantes de `packlib.py`
(ciro/dora/luzia/vera + `pack_writer.py`), três parsers SFZ e três
validadores nas pastas por agente em `kits/`. Cada frente nova pagou o
custo de reescrever e revalidar a mesma base.

Regra daqui em diante:

1. **Base canônica única**: `conversao/converter.py` (leitor SFZ +
   mapeamento manual) e `conversao/validar_pack.py` (validador
   independente). Kit novo = tabela de mapeamento + config de calibração,
   nunca um packlib novo.
2. Formato diferente (DrumGizmo XML, pastas WAV) ganha só um **leitor**
   que produz peça→articulação→camada→take→stems; escrita do pack,
   medição (com `cache_medicoes.py`), manifest e relatório são os da base.
3. Sem-bleed **deriva** do pack cheio (reescreve kit.json/manifest), nunca
   reconverte áudio.
4. Conversores por kit existentes ficam como registro do que gerou cada
   pack; não são apagados nem reexecutados sem necessidade.
5. Todo comando pesado entra pelo `pipeline.py` no estágio certo
   (download 2, conversão 2, validação 2, render 1).
