# OpenDrums — exportacao de sprites a partir de um .blend aprovado.
# Otto (sprites). Roda DENTRO do Blender:
#   blender -b <cena.blend> --python export_sprites.py -- \
#       --slot snare --kit studio --peca snare --diametro 14 \
#       --out renders/snare-snare@2x.png [--res 2560x1440] [--samples 96]
# Camadas de sala (mesma camera/luz da cena aprovada):
#   --camada bg --sala clube --objects Kit,Hardware --out renders/sala-clube@2x.jpg
#       (--objects = raizes a ESCONDER: kit + hardware; fundo sem kit)
#   --camada fg --sala clube --objects Estantes,Mics,Banquinho \
#       --out renders/fg-sala-clube@2x.png   (raizes do foreground, holdout no resto)
# Peca na cena nova: --objects Raiz1,Raiz2 sobrescreve objetosV1/objetosV2 do
# slots.json (nomes da cena nova vem da frente visual; objetosV2 vazio = ainda
# nao aprovado). Lote: --queue fila.json (lista de jobs com as mesmas chaves)
# + --skip-existing p/ retomar sem re-renderizar.
# Regras de seguranca:
#  - NUNCA salva o .blend (nem save_as); a cena da outra frente nao e tocada.
#  - Recusa escrever em aprovado/, blender/ ou interface/assets/.
#  - FILA UNICA de render: --lock <arquivo> (padrao /tmp/opendrums-render.lock)
#    com flock nao-bloqueante; se a frente visual estiver renderizando, este
#    script RECUSA em vez de competir por CPU/RAM (~7,8 GiB na VM).
#  - --dry-run so lista objetos casados/faltantes; nao renderiza nem escreve.
#  - Modo padrao HOLDOUT: resto da cena presente na luz/oclusao, transparente
#    no alfa (provado: dif. de cor 13,9 vs 48,1 do isolado). --raio 4 limita
#    o holdout a objetos proximos (preview rapido, dif. 23,6).
#  - Render so na regiao (border) da peca projetada + margem (full-frame
#    holdout levou 12m51 a 1280x720/32 samples nesta VM).
#  - Sidecar <out>.json: slot/kit/peca/sala/camada/diametro + regiao em fracao
#    do canvas, consumido pelo postprocess.py.
import json, os, sys

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
except ImportError:
    print(__doc__ or "export_sprites.py roda dentro do Blender (bpy ausente).")
    print("Uso: blender -b <cena.blend> --python export_sprites.py -- --slot snare --out <png> [--dry-run]")
    sys.exit(2)

GEOMETRIA = ("MESH", "CURVE", "SURFACE", "FONT")
PROIBIDO = ("/aprovado/", "/blender/", "/interface/assets/")


def descendentes(raiz):
    out, fila = [], [raiz]
    while fila:
        o = fila.pop(); out.append(o); fila.extend(o.children)
    return out


def resolver_objetos(nomes):
    objetos, faltantes = [], []
    for nome in nomes:
        o = bpy.data.objects.get(nome)
        if o is None:
            faltantes.append(nome)
        else:
            objetos.extend(descendentes(o))
    return objetos, faltantes


def adquirir_lock(caminho):
    """Fila unica: retorna o fd travado ou sai recusando (sem esperar)."""
    try:
        import fcntl
    except ImportError:
        print("[sprites] AVISO: fcntl ausente, sem lock de fila unica")
        return None
    fd = os.open(caminho, os.O_CREAT | os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f"[sprites] RECUSADO: fila de render ocupada ({caminho}) — "
                 "a frente visual tem a fila unica; tente quando ela liberar")
    return fd


def render_job(cfg, job):
    slot_id = job.get("slot")
    camada = job.get("camada", "peca")
    out = job.get("out")
    dry = job.get("dry_run", False)
    res = job.get("res", "2560x1440")
    samples = int(job.get("samples", 96))
    engine = job.get("engine", "cycles")
    modo = job.get("mode", "holdout")
    raio = float(job.get("raio", 999))

    slots = {s["id"]: s for s in cfg["slots"]}
    slots.update({e["id"]: e for e in cfg.get("posicoesExtra", [])})
    if camada == "peca" and slot_id not in slots:
        sys.exit(f"slot desconhecido: {slot_id} (validos: {sorted(slots)})")
    slot = slots.get(slot_id, {})

    if job.get("objects"):
        nomes = [n.strip() for n in str(job["objects"]).split(",") if n.strip()]
    elif camada == "peca":
        nomes = slot.get("objetosV2") or slot.get("objetosV1") or []
        if not nomes:
            sys.exit(f"slot {slot_id} sem objetos (objetosV2 vazio e sem posicao "
                     "na v1) — posicao canonica aguardando a cena nova aprovada")
    else:
        sys.exit(f"--camada {camada} exige --objects com as raizes "
                 + ("a esconder (kit+hardware)" if camada == "bg" else "do foreground"))

    objetos, faltantes = resolver_objetos(nomes)
    rotulo = slot_id or f"{camada}/{job.get('sala')}"
    print(f"[sprites] {rotulo} camada={camada} raizes={nomes} "
          f"objetos={len(objetos)} faltantes={faltantes}")
    for o in objetos:
        print(f"[sprites]   objeto: {o.name}")
    if faltantes:
        sys.exit(f"objetos faltantes no .blend: {faltantes} "
                 "(nomes da cena nova vem da frente visual via --objects/objetosV2)")
    if dry:
        print("[sprites] dry-run: nada renderizado, nada escrito, .blend nao salvo.")
        return
    if not out:
        sys.exit("--out obrigatorio fora do dry-run")
    out_abs = os.path.abspath(out)
    for proibido in PROIBIDO:
        if proibido in out_abs.replace(os.sep, "/"):
            sys.exit(f"recusado: nao escrever em {proibido} (estado congelado/aprovado)")
    if job.get("skip_existing") and os.path.exists(out_abs):
        print(f"[sprites] skip-existing: {out_abs} ja existe, nao re-renderiza")
        return
    os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)

    scene = bpy.context.scene
    w, h = (int(v) for v in res.lower().split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    obj_set = set(objetos)
    geo = [o for o in objetos if o.type in GEOMETRIA]
    centro = (sum((o.matrix_world.translation for o in geo), Vector())
              / max(1, len(geo)))

    if camada == "bg":
        for o in bpy.data.objects:
            if o.type not in ("LIGHT", "CAMERA"):
                o.hide_render = o in obj_set
        scene.render.use_border = False
        scene.render.film_transparent = False
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.color_mode = "RGB"
        regiao = {"x0": 0.0, "x1": 1.0, "y0DeCima": 0.0, "y1DeCima": 1.0}
    else:
        if modo == "holdout":
            col = bpy.data.collections.new("HOLDOUT_SPRITES")
            scene.collection.children.link(col)
            n_hold = 0
            for o in list(bpy.data.objects):
                if o.type in ("LIGHT", "CAMERA") or o in obj_set:
                    continue
                perto = (o.type in GEOMETRIA
                         and (o.matrix_world.translation - centro).length <= raio)
                if perto:
                    for c in list(o.users_collection):
                        c.objects.unlink(o)
                    col.objects.link(o); n_hold += 1
                else:
                    o.hide_render = True

            def marca(lc):
                if lc.collection == col:
                    lc.holdout = True
                for ch in lc.children:
                    marca(ch)
            marca(bpy.context.view_layer.layer_collection)
            print(f"[sprites] holdout: {n_hold} objetos a <= {raio:g} m na luz/oclusao")
        else:
            for o in bpy.data.objects:
                if o.type not in ("LIGHT", "CAMERA"):
                    o.hide_render = o not in obj_set
        xs, ys = [], []
        for o in geo:
            for canto in o.bound_box:
                p = world_to_camera_view(scene, scene.camera,
                                         o.matrix_world @ Vector(canto))
                xs.append(p.x); ys.append(p.y)
        if not xs:
            sys.exit("peca sem geometria projetavel (bound_box vazio)")
        margem = 0.03
        bx0, bx1 = max(0.0, min(xs) - margem), min(1.0, max(xs) + margem)
        by0, by1 = max(0.0, min(ys) - margem), min(1.0, max(ys) + margem)
        scene.render.use_border = True
        scene.render.use_crop_to_border = True
        scene.render.border_min_x, scene.render.border_max_x = bx0, bx1
        scene.render.border_min_y, scene.render.border_max_y = by0, by1
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        regiao = {"x0": bx0, "x1": bx1, "y0DeCima": 1.0 - by1, "y1DeCima": 1.0 - by0}
        print(f"[sprites] regiao x[{bx0:.3f},{bx1:.3f}] y-baixo[{by0:.3f},{by1:.3f}]")

    with open(out_abs + ".json", "w") as f:
        json.dump({"slot": slot_id, "camada": camada, "kit": job.get("kit"),
                   "peca": job.get("peca"), "sala": job.get("sala"),
                   "diametroPol": job.get("diametro"), "modo": modo,
                   "res": res, "samples": samples, "engine": engine,
                   "regiaoFracaoCanvas": regiao}, f)
    scene.render.filepath = out_abs
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = False  # build local sem OpenImageDenoiser
    else:
        scene.render.engine = ("BLENDER_EEVEE_NEXT" if hasattr(scene, "eevee")
                               else "BLENDER_EEVEE")
    bpy.ops.render.render(write_still=True)
    print(f"[sprites] renderizado: {out_abs} {w}x{h} engine={engine} "
          f"samples={samples} (.blend NAO salvo)")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    config = opt("--config", os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "slots.json"))
    with open(config) as f:
        cfg = json.load(f)

    if opt("--queue"):
        with open(opt("--queue")) as f:
            jobs = json.load(f)
        for job in jobs:
            job.setdefault("dry_run", "--dry-run" in argv)
            job.setdefault("skip_existing", "--skip-existing" in argv)
    else:
        jobs = [{
            "slot": opt("--slot"), "camada": opt("--camada", "peca"),
            "kit": opt("--kit"), "peca": opt("--peca"), "sala": opt("--sala"),
            "diametro": float(opt("--diametro")) if opt("--diametro") else None,
            "objects": opt("--objects"), "out": opt("--out"),
            "res": opt("--res", "2560x1440"), "samples": opt("--samples", "96"),
            "engine": opt("--engine", "cycles"), "mode": opt("--mode", "holdout"),
            "raio": opt("--raio", "999"), "dry_run": "--dry-run" in argv,
            "skip_existing": "--skip-existing" in argv,
        }]

    # Dry-run nao renderiza: nao disputa a fila. Render de verdade trava.
    lock_fd = None
    if not all(j.get("dry_run") for j in jobs):
        lock_fd = adquirir_lock(opt("--lock", "/tmp/opendrums-render.lock"))
    try:
        for job in jobs:
            render_job(cfg, job)
    finally:
        if lock_fd is not None:
            os.close(lock_fd)


if __name__ == "__main__":
    main()
