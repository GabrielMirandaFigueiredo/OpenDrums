#!/usr/bin/env python3
"""Calibração de ganhos método Studio (CALIBRACAO-GANHOS.md) p/ packs da VERA.

Mede cada take da camada do topo somando os stems como o motor soma
(close/bleed mono com pan constante-potência da peça; estéreo/buses sem pan),
só stems default (optional fora), com mapa de mic proposto por kit.
Solver: pico mediano da articulação principal -> alvo por família/peça;
articulações com offset relativo e teto de trim [-6,+16] dB; peça [-12,+12].
Áudio intocado: só gain_db em kit.json + manifest atualizado.
Também mede pior caso vel127 (kick+snare+crash+hihat aberto+floor/tom grave,
take de maior pico de cada um, somados alinhados) antes (unity) e depois,
com true-peak aprox. 4x (scipy resample_poly).
Uso: calibrar_pack.py <pack_dir> <config_json> <saida_json>
"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np

def decode(pack, stem):
    raw = subprocess.run(["ffmpeg","-v","error","-i",str(Path(pack)/stem["file"]),
                          "-f","f32le","-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype="<f4").astype(np.float64)
    ch = stem["channels"]
    return a.reshape(-1, ch) if ch == 2 else a.reshape(-1, 1)

def pan_gains(pan):
    ang = (max(-1,min(1,pan))+1)*0.25*math.pi
    return math.cos(ang), math.sin(ang)

def sum_take(pack, piece, take, cfg, mode):
    """mode: 'unity' (tudo 0dB, só default) | 'proposta' (mapa de mic) |
    'calibrado' (gain_db do kit.json já aplicado + peça/art)"""
    n = take["stems"][0]["frames"]
    L = np.zeros(n); R = np.zeros(n)
    pl, pr = pan_gains(cfg.get("pans", {}).get(piece["id"], 0.0))
    for s in take["stems"]:
        if s.get("optional"):
            continue
        if mode == "unity":
            g_db = 0.0
        elif mode == "proposta":
            g_db = cfg["stem_gain_db"].get(f"{s['role']}:{s['name']}",
                    cfg["stem_gain_db"].get(s["role"], 0.0))
            if cfg.get("use_source_trim_db"):
                g_db += s.get("source_trim_db", 0.0)
        else:
            g_db = s.get("gain_db", 0.0)
        g = 10**(g_db/20)
        a = decode(pack, s)
        if a.shape[1] == 2:
            L += a[:,0]*g; R += a[:,1]*g
        else:
            L += a[:,0]*g*pl; R += a[:,0]*g*pr
    return L, R

def stats(L, R, sr):
    pk = max(np.max(np.abs(L)) if len(L) else 0, np.max(np.abs(R)) if len(R) else 0)
    def rms(m):
        m = min(m, len(L))
        return math.sqrt((np.dot(L[:m],L[:m])+np.dot(R[:m],R[:m]))/(2*m)) if m else 0
    db = lambda x: round(20*math.log10(max(x,1e-9)),2)
    return {"peak_dbfs": db(pk), "rms100_dbfs": db(rms(sr//10)),
            "rms300_dbfs": db(rms(sr*3//10)), "rms_dbfs": db(rms(len(L)))}

def median_top(pack, kit, cfg, mode):
    out = {}
    for piece in kit["pieces"]:
        for art in piece["articulations"]:
            top = max(art["layers"], key=lambda l: l["vel_max"])
            rows = []
            for take in top["takes"]:
                L,R = sum_take(pack, piece, take, cfg, mode)
                if mode == "calibrado":
                    g = 10**((piece.get("gain_db",0)+art.get("gain_db",0))/20)
                    L,R = L*g, R*g
                rows.append(stats(L,R,kit["sample_rate"]))
            med = {k: round(float(np.median([r[k] for r in rows])),2) for k in rows[0]}
            med["n_takes"] = len(rows)
            med["vel_range"] = [top["vel_min"], top["vel_max"]]
            out[(piece["id"], art["id"])] = med
    return out

def worst_case(pack, kit, cfg, mode):
    picks = []
    for pid, aid in cfg["worst_case"]:
        piece = next((p for p in kit["pieces"] if p["id"]==pid), None)
        if not piece: continue
        art = next((a for a in piece["articulations"] if a["id"]==aid), None)
        if not art: continue
        top = max(art["layers"], key=lambda l: l["vel_max"])
        best = None
        for take in top["takes"]:
            L,R = sum_take(pack, piece, take, cfg, mode)
            if mode == "calibrado":
                g = 10**((piece.get("gain_db",0)+art.get("gain_db",0))/20)
                L,R = L*g, R*g
            pk = max(np.max(np.abs(L)), np.max(np.abs(R)))
            if best is None or pk > best[0]: best = (pk, L, R)
        picks.append((pid, aid, best[1], best[2]))
    n = max(len(p[2]) for p in picks)
    L = np.zeros(n); R = np.zeros(n)
    for _,_,l,r in picks:
        L[:len(l)] += l; R[:len(r)] += r
    st = stats(L,R,kit["sample_rate"])
    try:
        from scipy.signal import resample_poly
        tp = max(np.max(np.abs(resample_poly(L,4,1))), np.max(np.abs(resample_poly(R,4,1))))
        st["true_peak_dbtp_approx4x"] = round(20*math.log10(max(tp,1e-9)),2)
    except Exception as e:
        st["true_peak_dbtp_approx4x"] = None
    st["pieces"] = [f"{p}/{a}" for p,a,_,_ in picks]
    return st

def main():
    pack, cfg_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    cfg = json.loads(Path(cfg_path).read_text())
    kit = json.loads((Path(pack)/"kit.json").read_text())
    print("medindo unity (antes)...", flush=True)
    antes = median_top(pack, kit, cfg, "unity")
    wc_antes = worst_case(pack, kit, cfg, "unity")
    print("medindo proposta (mapa de mic)...", flush=True)
    prop = median_top(pack, kit, cfg, "proposta")
    # solver
    cal = {"kit": kit["id"], "date": "2026-12-28", "method": "Studio (CALIBRACAO-GANHOS.md)",
           "reference": "vel127 camada do topo, pan padrao, faders/master unity, stems default",
           "stem_gain_db": cfg["stem_gain_db"], "pieces": {}}
    for piece in kit["pieces"]:
        pid = piece["id"]
        main_art = cfg["main_articulation"][pid]
        target = cfg["target_peak_dbfs"][pid]
        m = prop[(pid, main_art)]
        gain = round(max(-12.0, min(12.0, target - m["peak_dbfs"])),2)
        entry = {"gain_db": gain, "main_articulation": main_art,
                 "target_peak_dbfs": target,
                 "peak_antes_unity_dbfs": antes[(pid,main_art)]["peak_dbfs"],
                 "peak_proposta_dbfs": m["peak_dbfs"],
                 "rms100_antes_unity_dbfs": antes[(pid,main_art)]["rms100_dbfs"],
                 "articulations": {}}
        for art in piece["articulations"]:
            aid = art["id"]; mm = prop[(pid,aid)]
            if aid == main_art:
                trim = 0.0
            else:
                off = cfg["art_offset_db"].get(f"{pid}/{aid}",
                      cfg["art_offset_db"].get(aid))
                if off is None:
                    sys.exit(f"SEM OFFSET: {pid}/{aid}")
                trim = round(max(-6.0, min(16.0, target+off-(mm["peak_dbfs"]+gain))),2)
            entry["articulations"][aid] = {
                "gain_db": trim, "offset_target_db": (0.0 if aid==main_art else off),
                "peak_antes_unity_dbfs": antes[(pid,aid)]["peak_dbfs"],
                "peak_final_dbfs": round(mm["peak_dbfs"]+gain+trim,2),
                "rms100_final_dbfs": round(mm["rms100_dbfs"]+gain+trim,2),
                "n_takes_top": mm["n_takes"]}
        cal["pieces"][pid] = entry
        print(f"{pid:22s} main={main_art:16s} antes {entry['peak_antes_unity_dbfs']:7.2f} "
              f"proposta {m['peak_dbfs']:7.2f} gain {gain:+6.2f} alvo {target:.1f}")
    # aplica no kit.json
    for piece in kit["pieces"]:
        cp = cal["pieces"][piece["id"]]
        piece["gain_db"] = cp["gain_db"]
        for art in piece["articulations"]:
            art["gain_db"] = cp["articulations"][art["id"]]["gain_db"]
            for layer in art["layers"]:
                for take in layer["takes"]:
                    for s in take["stems"]:
                        if s.get("optional"):
                            s["gain_db"] = cfg.get("optional_gain_db", -60.0)
                        else:
                            s["gain_db"] = cfg["stem_gain_db"].get(
                                f"{s['role']}:{s['name']}",
                                cfg["stem_gain_db"].get(s["role"],0.0))
                            if cfg.get("use_source_trim_db"):
                                s["gain_db"] = round(s["gain_db"] +
                                    s.get("source_trim_db", 0.0), 2)
    kit["calibration"] = {"date":"2026-12-28","doc":"CALIBRACAO-GANHOS.md (metodo Studio)",
        "reference": cal["reference"],
        "note":"gain_db peca/articulacao/stem; audio sem normalizacao/EQ/trim; stems optional a -60dB (nao somam por padrao)"}
    text = json.dumps(kit, indent=1, ensure_ascii=False)
    (Path(pack)/"kit.json").write_text(text)
    import hashlib
    digest = hashlib.sha256(text.encode()).hexdigest()
    man = Path(pack)/"manifest.sha256"
    if man.exists():
        lines=[]
        for line in man.read_text().splitlines(True):
            parts=line.split()
            if len(parts)==2 and parts[1]=="kit.json":
                line=f"{digest}  kit.json\n"
            lines.append(line)
        man.write_text("".join(lines))
    print("medindo calibrado (depois, conferencia)...", flush=True)
    depois = median_top(pack, kit, cfg, "calibrado")
    for piece in kit["pieces"]:
        for art in piece["articulations"]:
            e = cal["pieces"][piece["id"]]["articulations"][art["id"]]
            e["peak_depois_medido_dbfs"] = depois[(piece["id"],art["id"])]["peak_dbfs"]
            e["rms100_depois_medido_dbfs"] = depois[(piece["id"],art["id"])]["rms100_dbfs"]
    cal["worst_case_antes_unity"] = wc_antes
    cal["worst_case_depois"] = worst_case(pack, kit, cfg, "calibrado")
    print("pior caso antes", wc_antes); print("pior caso depois", cal["worst_case_depois"])
    Path(out_path).write_text(json.dumps(cal, indent=1, ensure_ascii=False))
    print("->", out_path)

if __name__ == "__main__":
    main()
