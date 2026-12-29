#!/usr/bin/env python3
"""OpenDrums — validacao e inventario do pipeline de sprites (Tito/Severa).

Uso:
  validate.py [dir-com-manifesto]     (padrao: prova/)
      Manifesto x arquivos, convencao de nomes, alfa (maximo/cobertura/
      semi-transparente/borda do recorte), tamanho real (escala
      diametro/canonico, diametro assumido), hit-test simulado a 1/4 do
      canvas (alfa > 0,35, maior z ganha, zonas por raio), orcamento.
  validate.py --inventario [--strict]
      Inventario existe x falta a partir dos packs (packs/*/kit.json),
      interface/assets/kit-real e previews (so nomes): pecas por kit,
      Frankensnare 17, Hat 20", pool de pecas doadoras por slot, matriz
      kit x sala 11x8, bg/fg. Escreve inventario.json e placeholders.json
      (placeholder nomeado p/ tudo sem render final) nesta pasta.
      --strict: sai 1 se falta render final (gate do lote, nao do dia a dia).
Sem render pesado: so leitura de JSON/PNG pequeno (histograma, mascara 1/4).
"""
import json, os, re, sys
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
CFG = json.load(open(os.path.join(BASE, "slots.json")))
LIM = CFG.get("limiares", {})
SLOTS = {s["id"]: s for s in CFG["slots"]}
SLOTS.update({e["id"]: e for e in CFG.get("posicoesExtra", [])})
ALFA_HIT = int(round(LIM.get("alfaHit", 0.35) * 255))

# Peca fora dos slots do pack -> posicao visual proposta (SPRITES-HITTEST §4/§5).
# Proposta de inventario, nao decisao: posicoes extra dependem de Gabriel.
EXTRA_SLOT = {
    "kick-l": "kick2", "ride-l": "ride2", "crash3": "crash3",
    "china2": "china2", "splash2": "splash2", "splash-broken": "splash2",
    "china-10": "china2", "china-8": "china2", "zilbel": "china2",
    "kick-cajon": "kick2", "tom8": "tom4", "tom14": "tom4",
    "snare2": "snare", "flat-ride": "ride2", "ride-sizzle19": "ride2",
    "stack": "ride2", "woodblock": "cowbell", "noises": None,
}
SEM_SPRITE = {"noises"}          # efeito sonoro sem instrumento visual proprio
REUSA_SPRITE = {"hihat-20-down": "hihat-20"}   # pitch-shift: mesmo visual


def alfa_hist_stats(im):
    alfa = im.getchannel("A")
    hist = alfa.histogram()
    total = alfa.width * alfa.height
    return {
        "alfaMaximo": max(i for i, n in enumerate(hist) if n),
        "cobertura": sum(hist[ALFA_HIT + 1:]) / total if total else 0,
        "semiPct": 100.0 * sum(hist[17:ALFA_HIT + 1]) / total if total else 0,
        "tocaBorda": bool(alfa.point(lambda a: 255 if a > ALFA_HIT else 0)
                          .getbbox() and (
                              alfa.crop((0, 0, alfa.width, 1)).getextrema()[1] > ALFA_HIT or
                              alfa.crop((0, alfa.height - 1, alfa.width, alfa.height)).getextrema()[1] > ALFA_HIT or
                              alfa.crop((0, 0, 1, alfa.height)).getextrema()[1] > ALFA_HIT or
                              alfa.crop((alfa.width - 1, 0, alfa.width, alfa.height)).getextrema()[1] > ALFA_HIT)),
    }


def validar_manifesto(alvo):
    man = json.load(open(os.path.join(alvo, "manifesto.json")))
    erros, avisos = [], []
    nome_ok = re.compile(r"^[a-z0-9][a-z0-9-]*(@2x)?\.(png|jpg)$")
    mascaras = {}   # chave -> (z, Image L 320x180)
    total_bytes = 0
    for chave, s in man["sprites"].items():
        arq = s["arquivo"]
        if not nome_ok.match(os.path.basename(arq)):
            erros.append(f"{chave}: nome fora da convencao: {arq}")
        p = os.path.join(alvo, arq)
        if not os.path.exists(p):
            erros.append(f"{chave}: arquivo ausente {p}"); continue
        total_bytes += os.path.getsize(p)
        im = Image.open(p)
        if list(im.size) != s.get("tamanhoPx"):
            erros.append(f"{chave}: tamanho {im.size} != manifesto {s.get('tamanhoPx')}")
        if s.get("tipo") == "bg":
            if im.size[0] < 1280:
                avisos.append(f"{chave}: fundo {im.size} abaixo do canvas 1x (master esperado 2560x1440)")
            continue
        if im.mode != "RGBA":
            erros.append(f"{chave}: sem canal alfa ({im.mode})"); continue
        st = alfa_hist_stats(im)
        if st["alfaMaximo"] < LIM.get("alfaMaximoMinimo", 200):
            erros.append(f"{chave}: alfa maximo baixo {st['alfaMaximo']}")
        if st["cobertura"] < 0.03:
            avisos.append(f"{chave}: cobertura de alfa {st['cobertura']:.1%} (peca quase vazia?)")
        if st["cobertura"] > LIM.get("coberturaAlfaMax", 0.98):
            avisos.append(f"{chave}: cobertura {st['cobertura']:.1%} (recorte nao recortou?)")
        if st["semiPct"] > LIM.get("semiTransparenteAvisoPct", 35):
            avisos.append(f"{chave}: {st['semiPct']:.0f}% semi-transparente (franja/ruido de holdout?)")
        if st["tocaBorda"] or s.get("tocaBordaRecorte"):
            avisos.append(f"{chave}: alfa toca a borda do recorte (peca cortada ou margem curta)")
        # Tamanho real: escala = diametro da peca / diametro canonico do slot.
        slot_id = s.get("slot") or (chave if chave in SLOTS else None)
        canonico = s.get("diametroCanonicoPol") or (
            SLOTS[slot_id]["diametroCanonicoPol"] if slot_id in SLOTS else None)
        diametro = s.get("diametroPol")
        if diametro and canonico:
            escala = diametro / canonico
            if s.get("escalaTamanhoReal") and abs(s["escalaTamanhoReal"] - escala) > 0.01:
                erros.append(f"{chave}: escalaTamanhoReal {s['escalaTamanhoReal']} != {escala:.3f}")
            lo, hi = LIM.get("escalaTamanhoRealAviso", [0.5, 1.6])
            if not lo <= escala <= hi:
                avisos.append(f"{chave}: escala de tamanho real {escala:.2f} "
                              f"({diametro:g}\"/{canonico:g}\") fora de [{lo}, {hi}] — conferir posicao/oclusao")
        elif s.get("tipo") in (None, "peca"):
            avisos.append(f"{chave}: diametro nao informado — tamanho na tela usa canonico assumido")
        # Mascara de hit-test 1/4 do canvas, posicionada pelo manifesto.
        off = s.get("offsetFracaoCanvas"); tam = s.get("tamanhoFracaoCanvas")
        if off and tam:
            mask = Image.new("L", (320, 180), 0)
            mw, mh = max(1, round(tam[0] * 320)), max(1, round(tam[1] * 180))
            alfa_mini = im.getchannel("A").resize((mw, mh), Image.LANCZOS)
            mask.paste(alfa_mini.point(lambda a: 255 if a > ALFA_HIT else 0),
                       (round(off[0] * 320), round(off[1] * 180)))
            z = SLOTS[slot_id]["z"] if slot_id in SLOTS else 0
            mascaras[chave] = (z, slot_id, mask, s)

    # Hit-test simulado: centro de cada peca + zonas por raio (SPRITES §7).
    def vencedor(fx, fy):
        x, y = min(319, max(0, int(fx * 320))), min(179, max(0, int(fy * 180)))
        cand = [(z, ch) for ch, (z, _s, m, _e) in mascaras.items()
                if m.getpixel((x, y)) > 0]
        return max(cand)[1] if cand else None

    for chave, (z, slot_id, _m, s) in mascaras.items():
        off, tam = s["offsetFracaoCanvas"], s["tamanhoFracaoCanvas"]
        centro = s.get("centroFracaoCanvas") or [off[0] + tam[0] / 2, off[1] + tam[1] / 2]
        venc = vencedor(centro[0], centro[1])
        if venc is None:
            erros.append(f"{chave}: centro {centro} nao acerta nenhuma mascara (hit-test morto)")
        elif venc != chave:
            avisos.append(f"{chave}: centro coberto por {venc} (z maior) — area clicavel encolhe")
        raios = SLOTS[slot_id].get("zonasRaioNormalizado", []) if slot_id in SLOTS else []
        raio_x = (s.get("raioFracaoCanvas") or [tam[0] / 2])[0]
        for r in raios:
            fx = centro[0] + r * raio_x
            if fx < 1.0 and vencedor(fx, centro[1]) is None:
                avisos.append(f"{chave}: zona em raio {r} (+x) sem alfa — zona inalcancavel nesse lado")

    for slot in CFG["slots"]:
        if slot["id"] not in man["sprites"] and not any(
                s.get("slot") == slot["id"] for s in man["sprites"].values()):
            avisos.append(f"slot sem sprite neste lote: {slot['id']}"
                          + (" (sem posicao na cena v1)" if not slot["objetosV1"] else ""))
    orcamento = LIM.get("orcamentoAssetsMB", 45) * 1024 * 1024
    print(f"sprites validados: {len(man['sprites'])} | bytes: {total_bytes} "
          f"({total_bytes / 1048576:.1f} MB de {LIM.get('orcamentoAssetsMB', 45)} MB)")
    if total_bytes > orcamento:
        avisos.append("lote acima do orcamento de assets (WebP/fundo 1,5x entram na conversa)")
    for a in avisos: print("AVISO:", a)
    for e in erros: print("ERRO:", e)
    return 1 if erros else 0


def slot_da_peca(pack, peca):
    for s in pack.get("slots", []):
        if s.get("piece_id") == peca["id"]:
            return s["id"]
    if peca["id"] in EXTRA_SLOT:
        return EXTRA_SLOT[peca["id"]]
    fam = peca.get("family")
    return {"kick": "kick", "snare": "snare", "tom": "tom4", "hihat": "hihat",
            "cymbal": "crash2", "crash": "crash2", "ride": "ride2",
            "splash": "splash2", "china": "china2"}.get(fam)


def inventario():
    kits = [k["id"] for k in CFG["kits"]]
    salas = [s["id"] for s in CFG["salas"]]
    interface = os.path.join(ROOT, "interface/assets/kit-real")
    man_if = {}
    if os.path.exists(os.path.join(interface, "manifesto.json")):
        man_if = json.load(open(os.path.join(interface, "manifesto.json")))
    sprites_if = sorted(os.listdir(os.path.join(interface, "sprites"))) \
        if os.path.isdir(os.path.join(interface, "sprites")) else []
    cenas_if = sorted(os.listdir(os.path.join(interface, "cenas"))) \
        if os.path.isdir(os.path.join(interface, "cenas")) else []

    def existe_final(rel):
        return any(os.path.exists(os.path.join(d, rel)) for d in
                   (os.path.join(ROOT, "assets"), os.path.join(BASE, "assets"),
                    os.path.join(ROOT, "interface/assets")))

    pecas, placeholders, doadoras = [], [], {}
    fontes = [(k, f"packs/{k}-kit/kit.json", "kit") for k in kits] + [
        ("frankensnare", "packs/frankensnare/kit.json", "biblioteca"),
        ("hat-with-the-phat", "packs/hat-with-the-phat/kit.json", "biblioteca"),
        ("percussao", "packs/percussao/kit.json", "percussao")]
    for fonte_id, rel, tipo in fontes:
        pack = json.load(open(os.path.join(ROOT, rel)))
        for peca in pack["pieces"]:
            slot = slot_da_peca(pack, peca)
            if tipo == "biblioteca" and fonte_id == "frankensnare" \
                    and peca["id"] in CFG["bibliotecas"][0]["extrasPercussao"]:
                slot, destino = "percussao", f"assets/percussao/{peca['id']}@2x.png"
            elif tipo == "percussao":
                slot, destino = "percussao", f"assets/percussao/{peca['id']}@2x.png"
            elif fonte_id == "frankensnare":
                destino = f"assets/biblioteca/frankensnare/{peca['id']}@2x.png"
            elif fonte_id == "hat-with-the-phat":
                destino = "assets/biblioteca/hat-phat/hihat-20-{topo,baixo}@2x.png"
            elif peca.get("family") == "hihat":
                destino = f"assets/kits/{fonte_id}/hihat-{peca['id']}-{{topo,baixo}}@2x.png"
            else:
                destino = f"assets/kits/{fonte_id}/{slot}-{peca['id']}@2x.png"
            n_sprites = 0 if peca["id"] in SEM_SPRITE or peca["id"] in REUSA_SPRITE \
                else 2 if peca.get("family") == "hihat" else 1
            canonico = SLOTS[slot]["diametroCanonicoPol"] if slot in SLOTS else None
            entrada = {
                "fonte": fonte_id, "tipo": tipo, "peca": peca["id"],
                "familia": peca.get("family"), "slot": slot,
                "diametroPol": peca.get("diameter_in"),
                "profundidadePol": peca.get("depth_in"),
                "diametroAssumido": peca.get("diameter_in") is None,
                "escalaTamanhoReal": (round(peca["diameter_in"] / canonico, 3)
                                      if peca.get("diameter_in") and canonico else None),
                "spritesEsperados": n_sprites, "arquivoEsperado": destino,
                "estado": ("sem-sprite (efeito)" if peca["id"] in SEM_SPRITE
                           else f"reusa sprite de {REUSA_SPRITE[peca['id']]}"
                           if peca["id"] in REUSA_SPRITE
                           else "final" if existe_final(destino.split("{")[0])
                           else "placeholder nomeado"),
            }
            pecas.append(entrada)
            if slot in SLOTS and tipo != "percussao" and peca["id"] not in REUSA_SPRITE:
                doadoras.setdefault(slot, []).append(f"{fonte_id}/{peca['id']}")
            if entrada["estado"] == "placeholder nomeado":
                motivo = ("sem posicao canonica na cena v1 (splash/china/cowbell/tambourine)"
                          if slot in ("splash", "china", "cowbell", "tambourine")
                          else "aguardando render holdout no padrao visual novo")
                placeholders.append({
                    "nome": f"{fonte_id} · {peca['id']} ({slot})",
                    "arquivoEsperado": destino, "motivo": motivo,
                    "dependeDe": "frente visual aprovar iluminacao/pratos/cenarios + fila de render"})

    # Fundos/foregrounds por sala (compoem as 88 combinacoes kit x sala).
    camadas_sala = []
    for sala in CFG["salas"]:
        for camada, rel in (("bg", sala["fundo"]), ("fg", sala["foreground"])):
            estado = "final" if existe_final(rel.replace("assets/", "", 1)) \
                else "placeholder nomeado"
            camadas_sala.append({"sala": sala["id"], "camada": camada,
                                 "arquivoEsperado": rel, "estado": estado,
                                 "cenaInterface1x": sala["cenaInterface1x"],
                                 "previewBlender": sala["previewBlender"]})
            if estado != "final":
                placeholders.append({
                    "nome": f"{'fundo' if camada == 'bg' else 'foreground'} · {sala['nome']}",
                    "arquivoEsperado": rel,
                    "motivo": "sem render de sala sem kit / hardware frontal no padrao novo",
                    "dependeDe": "frente visual (cenarios) aprovar + fila de render"})

    # Matriz kit x sala: o que a interface mostra hoje x modelo em camadas.
    matriz = {}
    for kit in kits:
        matriz[kit] = {}
        for sala in salas:
            if sala == "sala-grande":
                matriz[kit][sala] = f"cena 1x kit-{kit}.jpg (kit assado na Sala Grande)"
            elif kit == "studio":
                matriz[kit][sala] = f"cena 1x sala-{sala}.jpg (Studio assado na sala)"
            else:
                matriz[kit][sala] = "PLACEHOLDER nomeado (sem render kit x sala)"
                placeholders.append({
                    "nome": f"{kit} x {sala}",
                    "arquivoEsperado": f"composicao bg/fg sala-{sala} + sprites {kit} + grade",
                    "motivo": "cruzamento sem render; resolve com bg+fg+grade, nao com 70 renders",
                    "dependeDe": "bg/fg da sala + sprites do kit no padrao novo"})

    inv = {
        "geradoPor": "validate.py --inventario",
        "padraoVisual": CFG["padraoVisual"]["status"],
        "resumo": {
            "kits": len(kits), "salas": len(salas),
            "combinacoesKitSala": len(kits) * len(salas),
            "combinacoesComCena1x": sum(1 for k in matriz.values()
                                        for v in k.values() if "PLACEHOLDER" not in v),
            "combinacoesPlaceholder": sum(1 for k in matriz.values()
                                          for v in k.values() if "PLACEHOLDER" in v),
            "pecasTotal": len(pecas),
            "pecasBateriaBibliotecas": sum(1 for p in pecas if p["tipo"] != "percussao"),
            "pecasPercussao": sum(1 for p in pecas if p["tipo"] == "percussao"),
            "spritesEsperados": sum(p["spritesEsperados"] for p in pecas),
            "spritesFinais": sum(p["spritesEsperados"] for p in pecas
                                 if p["estado"] == "final"),
            "diametroConhecido": sum(1 for p in pecas if not p["diametroAssumido"]),
            "diametroAssumido": sum(1 for p in pecas if p["diametroAssumido"]),
            "bgFgEsperados": len(camadas_sala),
            "bgFgFinais": sum(1 for c in camadas_sala if c["estado"] == "final"),
            "placeholdersNomeados": len(placeholders),
        },
        "interfaceHoje": {
            "spritesPlaceholderGeometrico": sprites_if,
            "cenas1x": cenas_if,
            "slotsComSprite": sorted(man_if.get("slots", {})),
            "variantesCaixa": sorted(man_if.get("variantesCaixa", {})),
            "nota": "1x, recorte geometrico (snare = holdout v1); nenhum sprite final 2x no padrao novo",
        },
        "doadorasPorSlot": {k: {"total": len(v), "pecas": v}
                            for k, v in sorted(doadoras.items())},
        "pecas": pecas, "camadasSala": camadas_sala, "matrizKitSala": matriz,
    }
    json.dump(inv, open(os.path.join(BASE, "inventario.json"), "w"),
              indent=1, ensure_ascii=False)
    json.dump({"placeholders": placeholders},
              open(os.path.join(BASE, "placeholders.json"), "w"),
              indent=1, ensure_ascii=False)
    r = inv["resumo"]
    print(f"inventario: {r['pecasTotal']} pecas ({r['pecasBateriaBibliotecas']} bateria/bibliotecas "
          f"+ {r['pecasPercussao']} percussao), {r['spritesEsperados']} sprites esperados, "
          f"{r['spritesFinais']} finais no padrao novo")
    print(f"kit x sala: {r['combinacoesKitSala']} combinacoes, {r['combinacoesComCena1x']} com cena 1x, "
          f"{r['combinacoesPlaceholder']} placeholder nomeado; bg/fg {r['bgFgFinais']}/{r['bgFgEsperados']} finais")
    print(f"diametro conhecido {r['diametroConhecido']} | assumido (canonico) {r['diametroAssumido']} "
          f"| placeholders nomeados {r['placeholdersNomeados']}")
    for fonte in fontes:
        sub = [p for p in pecas if p["fonte"] == fonte[0]]
        print(f"  {fonte[0]:18s} pecas={len(sub):3d} sprites={sum(p['spritesEsperados'] for p in sub):3d} "
              f"diamConhecido={sum(1 for p in sub if not p['diametroAssumido']):2d}")
    print("doadoras por slot:", {k: len(v) for k, v in sorted(doadoras.items())})
    print("escrito: inventario.json, placeholders.json")
    return 1 if "--strict" in sys.argv and r["spritesFinais"] < r["spritesEsperados"] else 0


if __name__ == "__main__":
    if "--inventario" in sys.argv:
        sys.exit(inventario())
    alvo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "prova")
    sys.exit(validar_manifesto(alvo))
