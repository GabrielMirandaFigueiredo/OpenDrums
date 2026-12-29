#!/usr/bin/env python3
"""CIRO — calibração de ganhos Arena/Jazz pelo método do Studio
(CALIBRACAO-GANHOS.md): bleed baixo (-18), overhead/room -5, alvos de pico
por família (equilíbrio musical, não normalização igual), trims de
articulação com teto [-6,+16] dB, sem achatar dinâmica (só gain_db no
kit.json; áudio intocado). Referência: vel127, camada do topo, mediana dos
takes, pan padrão por peça, faders/master unity, soma como o motor soma
(close/bleed mono com pan na strip; overhead/room/extra estéreo nos buses;
extra mono no centro com pan law).

Uso:
  medir_calibrar.py <arena-kit|jazz-kit> medir     # CSV/JSON de medição
  medir_calibrar.py <arena-kit|jazz-kit> calibrar  # solver + aplica no pack
                                                   # (+ variante sem-bleed)
  medir_calibrar.py <arena-kit|jazz-kit> pior-caso # render somado antes/depois
"""
import csv
import hashlib
import itertools
import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "workspace/opendrums/conversao/kits/ciro"))
from packlib import decode_f32  # noqa: E402

ROOT = Path.home() / "workspace/opendrums"
OUT = ROOT / "calibracao/arena-jazz"

PAN = {"kick": 0.0, "kick-l": -0.05, "kick-r": 0.05, "snare": -0.08,
       "tom1": -0.25, "tom2": -0.1, "tom3": 0.05, "floor1": 0.15,
       "floor2": 0.30, "floor": 0.25, "hihat": -0.35, "crash1": 0.35,
       "crash2": -0.35, "ride": 0.30, "ride-l": -0.30, "ride-r": 0.30,
       "china": 0.40, "splash": -0.20, "flat-ride": -0.30}

# alvos de pico solo somado vel127 (dBFS) — mesmos do Studio por família
TARGET = {"kick": -11.0, "kick-l": -11.0, "kick-r": -11.0, "snare": -10.5,
          "tom1": -12.0, "tom2": -11.75, "tom3": -11.5, "floor1": -11.5,
          "floor2": -11.0, "floor": -11.0, "hihat": -16.0,
          "crash1": -12.5, "crash2": -13.5, "ride": -15.0, "flat-ride": -15.0,
          "ride-l": -15.0, "ride-r": -15.0, "china": -13.0, "splash": -14.0}

# alvo da articulação relativo à principal (dB) — tabela do Studio p/ nomes
# iguais; extensões nomeadas no relatório. Fallback 0 é sinalizado.
ART_OFFSET = {
    "hit": 0.0, "hit-contact": 0.5, "center": 0.0,
    "rimshot": -3.5, "sidestick": -6.0, "rim": -6.0, "rim-click": -6.0,
    "whisker": -12.0, "circle-whisker": -20.0, "rest": -14.0,
    "closed": 0.0, "closed-tip": -4.0, "closed-shank": 0.0,
    "semi-open": 1.5, "half-open": 1.5, "open": 1.0, "open-tip": -3.0,
    "open-shank": 1.0, "pedal": -3.5, "foot": -3.5, "splash-pedal": -3.5,
    "closed-whisker": -14.0, "open-whisker": -8.0,
    "tip": -3.0, "shank": 2.5, "edge": 0.0, "bow": 0.0, "bell": 1.5,
    "shank-bell": 3.0, "bell-chain": 1.5, "tip-chain": -2.0,
    "choke": -3.0, "muted": -6.0, "half-muted": -3.0,
    "buzz": -6.0, "roll": -6.0, "flam": -1.0, "drag": -6.0,
    "ghost": -14.0, "cross-stick": -6.0,
    # Jazz (Virtuosity): extensões nomeadas no relatório jazz-kit
    "off-center": -1.0, "stickshot": -6.0, "stickshot-alt": -6.0,
    "hand-muted": -6.0, "half-hand-muted": -3.0, "sizzle": -1.0,
    "three-quarter-open": 1.25, "splash": -8.0, "crash": 2.5,
}

# mapa de mic proposto (stem gain_db), igual p/ todas as peças do kit
STEM_GAIN = {
    "arena-kit": {"overhead": -5.0, "room": -5.0, "bleed": -18.0,
                  "close:snare-bottom": -5.0, "close": 0.0},
    "jazz-kit": {"overhead": -5.0, "room": -5.0, "bleed": -18.0,
                 "extra:mid": -8.0, "extra:vintage": -12.0,
                 "close:snare-bottom": -5.0, "close": 0.0, "extra": -8.0},
}
# offsets por (peça, articulação) que vencem a tabela genérica:
# snare "rest" do MuldjordKit é key 37 (sidestick), pico só ~5 dB abaixo do
# hit — offset de sidestick, não o -14 do ride "rest" do Studio.
ART_OFFSET_PIECE = {("snare", "rest"): -6.0}
MAIN_ART_PREF = ["hit", "center", "closed", "closed-shank", "bow", "edge"]


def stem_gain(kit_id, stem):
    m = STEM_GAIN[kit_id]
    return m.get(f"{stem['role']}:{stem['name']}", m.get(stem["role"], 0.0))


def pan_gains(pan):
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * 0.25 * math.pi
    return math.cos(angle), math.sin(angle)


def decode_take(pack, take):
    return [(s, decode_f32(pack / s["file"])[1]) for s in take["stems"]]


def sum_take(pack, piece_id, take, mode, kit_id, piece_gain=0.0, art_gain=0.0,
             include_bleed=True, decoded=None):
    """Soma um take em estéreo float64. mode: unity|proposta|pack."""
    pl, pr = pan_gains(PAN.get(piece_id, 0.0))
    L = R = None
    items = decoded if decoded is not None else decode_take(pack, take)
    for s, vals in items:
        if s["role"] == "bleed" and not include_bleed:
            continue
        if mode == "unity":
            g_db = 0.0
        elif mode == "proposta":
            g_db = stem_gain(kit_id, s)
        else:  # pack: gain_db gravados (stem+peça+articulação)
            g_db = s["gain_db"] + piece_gain + art_gain
        g = 10 ** (g_db / 20)
        if s["channels"] == 2:
            l, r = vals[:, 0].astype("float64") * g, vals[:, 1].astype("float64") * g
            if s["role"] in ("close", "bleed"):  # close estéreo: strip, sem pan extra
                pass
        else:
            mono = vals[:, 0].astype("float64") * g
            if s["role"] == "extra":  # bus mono no centro
                cl, cr = pan_gains(0.0)
                l, r = mono * cl, mono * cr
            else:
                l, r = mono * pl, mono * pr
        if L is None:
            L, R = l, r
        else:
            n = min(len(L), len(l)); L, R = L[:n] + l[:n], R[:n] + r[:n]
    return L, R


def stats(L, R, sr):
    import numpy as np
    peak = float(max(np.max(np.abs(L)), np.max(np.abs(R)))) if len(L) else 0.0
    def rms(n):
        n = min(n, len(L))
        return float(np.sqrt((np.sum(L[:n] ** 2) + np.sum(R[:n] ** 2)) / (2 * n))) if n else 0.0
    db = lambda x: round(20 * math.log10(max(x, 1e-9)), 2)
    return {"peak_db": db(peak), "rms_db": db(rms(len(L))),
            "rms100_db": db(rms(sr // 10)), "rms300_db": db(rms(sr * 3 // 10)),
            "dur_s": round(len(L) / sr, 2)}


def top_layer(art):
    return max(art["layers"], key=lambda l: l["vel_max"])


def measure_top(pack, kit):
    rows = []
    for piece in kit["pieces"]:
        for art in piece["articulations"]:
            layer = top_layer(art)
            for ti, take in enumerate(layer["takes"], 1):
                row = {"piece": piece["id"], "art": art["id"],
                       "vel_min": layer["vel_min"], "vel_max": layer["vel_max"],
                       "take": ti}
                decoded = decode_take(pack, take)
                for mode in ("unity", "proposta"):
                    L, R = sum_take(pack, piece["id"], take, mode, kit["id"],
                                    decoded=decoded)
                    s = stats(L, R, kit["sample_rate"])
                    row.update({f"{mode}_{k}": v for k, v in s.items()})
                # proposta sem bleed (p/ variante)
                L, R = sum_take(pack, piece["id"], take, "proposta", kit["id"],
                                include_bleed=False, decoded=decoded)
                row["proposta_sem_bleed_peak_db"] = stats(L, R, kit["sample_rate"])["peak_db"]
                rows.append(row)
                print(row, flush=True)
    return rows


def median_rows(rows):
    med = {}
    for r in rows:
        med.setdefault((r["piece"], r["art"]), []).append(r)
    out = {}
    for k, rs in med.items():
        out[k] = {f: st.median(r[f] for r in rs) for f in rs[0]
                  if isinstance(rs[0][f], (int, float)) and f not in ("take",)}
        out[k]["n_takes"] = len(rs)
    return out


def solve(kit, rows):
    med = median_rows(rows)
    pieces, warnings = {}, []
    for piece in kit["pieces"]:
        pid = piece["id"]
        art_ids = [a["id"] for a in piece["articulations"]]
        main = next((a for a in MAIN_ART_PREF if a in art_ids), art_ids[0])
        if pid not in TARGET:
            warnings.append(f"sem alvo p/ peça {pid}: usado -12")
        target = TARGET.get(pid, -12.0)
        m = med[(pid, main)]
        gain = round(max(-12.0, min(12.0, target - m["proposta_peak_db"])), 2)
        if abs(target - m["proposta_peak_db"]) > 12:
            warnings.append(f"{pid}: gain limitado a ±12 dB (precisava "
                            f"{target - m['proposta_peak_db']:+.2f})")
        entry = {"gain_db": gain, "main_articulation": main,
                 "target_peak_dbfs": target,
                 "measured_peak_unity_dbfs": m["unity_peak_db"],
                 "measured_peak_proposta_dbfs": m["proposta_peak_db"],
                 "final_peak_dbfs": round(m["proposta_peak_db"] + gain, 2),
                 "final_peak_sem_bleed_dbfs": round(
                     m["proposta_sem_bleed_peak_db"] + gain, 2),
                 "rms100_final_dbfs": round(m["proposta_rms100_db"] + gain, 2),
                 "articulations": {}}
        for art in piece["articulations"]:
            aid = art["id"]; mm = med[(pid, aid)]
            if aid == main:
                trim = 0.0
            else:
                off = ART_OFFSET_PIECE.get((pid, aid), ART_OFFSET.get(aid,
                        ART_OFFSET.get(aid.removesuffix("-snares-off"))))
                if off is None:
                    off = 0.0
                    warnings.append(f"sem offset definido p/ {pid}/{aid}: usado 0")
                want = target + off
                trim = round(max(-6.0, min(16.0,
                                 want - (mm["proposta_peak_db"] + gain))), 2)
                if trim in (-6.0, 16.0):
                    warnings.append(f"{pid}/{aid}: trim no teto {trim:+.1f} dB "
                                    f"(final {mm['proposta_peak_db'] + gain + trim:.2f}, "
                                    f"alvo {want:.1f})")
            entry["articulations"][aid] = {
                "gain_db": trim,
                "measured_peak_unity_dbfs": mm["unity_peak_db"],
                "measured_peak_proposta_dbfs": mm["proposta_peak_db"],
                "final_peak_dbfs": round(mm["proposta_peak_db"] + gain + trim, 2),
                "final_peak_sem_bleed_dbfs": round(
                    mm["proposta_sem_bleed_peak_db"] + gain + trim, 2),
                "rms100_final_dbfs": round(mm["proposta_rms100_db"] + gain + trim, 2),
                "n_takes_topo": mm["n_takes"],
            }
        pieces[pid] = entry
    cal = {"kit": kit["id"], "date": "2026-12-28",
           "reference": ("velocity 127, camada do topo, mediana dos takes, pan "
                         "padrão, micGain/faders/master unity, soma como o motor"),
           "stem_gain_db": STEM_GAIN[kit["id"]], "pieces": pieces,
           "warnings": warnings,
           "motor": {"velocity_curve_exp": 0.35, "layer_floor_gain": 0.82,
                     "mic_gain_default_db": {"close": 0, "overhead": 0,
                                             "room": 0, "bleed": 0}}}
    return cal


def apply_cal(pack, cal):
    pack = Path(pack)
    kit_path = pack / "kit.json"
    kit = json.loads(kit_path.read_text())
    n = 0
    for piece in kit["pieces"]:
        cp = cal["pieces"][piece["id"]]
        piece["gain_db"] = cp["gain_db"]
        for art in piece["articulations"]:
            art["gain_db"] = cp["articulations"][art["id"]]["gain_db"]
            for layer in art["layers"]:
                for take in layer["takes"]:
                    for s in take["stems"]:
                        s["gain_db"] = stem_gain(cal["kit"], s); n += 1
    kit["calibration"] = {
        "date": cal["date"], "doc": "CALIBRACAO-GANHOS.md (método do Studio)",
        "reference": cal["reference"],
        "note": "gain_db de peça/articulação/stem calibrados; áudio sem normalização/EQ/trim",
        "file": f"calibracao/arena-jazz/calibracao-{cal['kit']}.json",
    }
    text = json.dumps(kit, indent=1, ensure_ascii=False)
    kit_path.write_text(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    man = pack / "manifest.sha256"
    if man.exists():
        lines = []
        for line in man.read_text().splitlines(True):
            parts = line.split()
            if len(parts) == 2 and parts[1] == "kit.json":
                line = f"{digest}  kit.json\n"
            lines.append(line)
        man.write_text("".join(lines))
    print(f"aplicado em {pack}: {len(kit['pieces'])} peças, {n} stems")


def worst_case(pack, kit):
    """Kick+snare+crash+hihat aberto+surdo simultâneos vel127.
    Renderiza take1 e também o pior combo de RR entre os takes do topo
    (limitado), antes (unity) e depois (pack calibrado)."""
    want = [("kick", ["hit"]), ("kick-r", ["hit"]), ("snare", ["hit", "center"]),
            ("crash1", ["hit", "edge"]), ("hihat", ["open", "open-shank"]),
            ("floor2", ["hit"]), ("floor", ["hit", "center"]), ("floor1", ["hit"])]
    chosen, used_pieces = [], set()
    by_id = {p["id"]: p for p in kit["pieces"]}
    # um kick, um floor: prefere kick-r/floor2/floor/floor1 nessa ordem
    for pid, arts in want:
        if pid in by_id and not (pid.startswith("kick") and "kick" in used_pieces) \
                and not (pid.startswith("floor") and "floor" in used_pieces):
            piece = by_id[pid]
            art = next((a for a in piece["articulations"] if a["id"] in arts),
                       piece["articulations"][0])
            chosen.append((piece, art))
            used_pieces.add("kick" if pid.startswith("kick") else
                            "floor" if pid.startswith("floor") else pid)
    result = {"events": [f"{p['id']}/{a['id']} vel127" for p, a in chosen]}
    decoded_cand = [[decode_take(pack, take) for take in top_layer(art)["takes"]]
                    for piece, art in chosen]
    for mode in ("unity", "pack"):
        cand = []
        for ci, (piece, art) in enumerate(chosen):
            sums = []
            for decoded in decoded_cand[ci]:
                L, R = sum_take(pack, piece["id"], None, mode, kit["id"],
                                piece_gain=piece.get("gain_db", 0.0),
                                art_gain=art.get("gain_db", 0.0),
                                decoded=decoded)
                sums.append((L, R))
            cand.append(sums)
        combos = list(itertools.product(*[range(len(c)) for c in cand]))
        if len(combos) > 4096:
            combos = combos[:4096]
            result["combos_truncated"] = True
        best, best_combo = -1, None
        sr = kit["sample_rate"]
        for combo in combos:
            n = max(len(cand[i][combo[i]][0]) for i in range(len(cand)))
            n = min(n, sr * 4)
            import numpy as np
            L = np.zeros(n); R = np.zeros(n)
            for i in range(len(cand)):
                l, r = cand[i][combo[i]]
                m = min(n, len(l)); L[:m] += l[:m]; R[:m] += r[:m]
            peak = float(max(np.max(np.abs(L)), np.max(np.abs(R))))
            if peak > best:
                best, best_combo = peak, combo
        result[mode] = {"peak_dbfs": round(20 * math.log10(max(best, 1e-9)), 2),
                        "worst_rr_combo_take_idx": list(best_combo),
                        "combos_tested": len(combos)}
        print(mode, result[mode], flush=True)
    return result


def main():
    kit_id, cmd = sys.argv[1], sys.argv[2]
    pack = ROOT / "packs" / kit_id
    kit = json.loads((pack / "kit.json").read_text())
    if cmd == "medir":
        rows = measure_top(pack, kit)
        with open(OUT / f"medicao-{kit_id}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        json.dump(rows, open(OUT / f"medicao-{kit_id}.json", "w"), indent=1)
    elif cmd == "calibrar":
        rows = json.load(open(OUT / f"medicao-{kit_id}.json"))
        cal = solve(kit, rows)
        json.dump(cal, open(OUT / f"calibracao-{kit_id}.json", "w"),
                  ensure_ascii=False, indent=1)
        for pid, e in cal["pieces"].items():
            print(f"{pid:8s} {e['main_articulation']:12s} unity {e['measured_peak_unity_dbfs']:6.2f} "
                  f"proposta {e['measured_peak_proposta_dbfs']:6.2f} gain {e['gain_db']:+6.2f} "
                  f"-> {e['final_peak_dbfs']:6.2f} (sem bleed {e['final_peak_sem_bleed_dbfs']:6.2f}, "
                  f"rms100 {e['rms100_final_dbfs']:6.2f})")
            for aid, a in e["articulations"].items():
                if aid != e["main_articulation"]:
                    print(f"  {aid:20s} unity {a['measured_peak_unity_dbfs']:6.2f} "
                          f"trim {a['gain_db']:+6.2f} -> {a['final_peak_dbfs']:6.2f}")
        for w in cal["warnings"]:
            print("AVISO:", w)
        apply_cal(pack, cal)
        variant = ROOT / "packs" / f"{kit_id}-sem-bleed"
        if variant.exists():
            apply_cal(variant, cal)
    elif cmd == "pior-caso":
        res = worst_case(pack, kit)
        json.dump(res, open(OUT / f"pior-caso-{kit_id}.json", "w"), indent=1)
        print(json.dumps(res, indent=1))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
