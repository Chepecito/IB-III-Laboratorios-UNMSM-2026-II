"""
Instrumentación Biomédica III – Laboratorio 4: filtro pasa-bajos Sallen-Key (G09).

Calcula f0, Q y fc teóricos con R1 = R2 = 27 kΩ, C1 = 220 nF (realimentación) y
C2 = 100 nF (a tierra); lee el barrido de data/barrido.csv y obtiene:
  - fc medida por interpolación lineal en −3 dB y su error
  - pendientes entre puntos de la zona de atenuación
  - diferencia entre el análisis transitorio, el AC y el modelo teórico |H(f)|
  - ganancia a 40, 150 y 500 Hz a partir de la curva AC exportada (sim/bode_ac.txt)
"""

import csv
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
R, C1, C2 = 27e3, 220e-9, 100e-9


def h_db(f, f0, q):
    x = f / f0
    return -10 * math.log10((1 - x * x) ** 2 + (x / q) ** 2)


def curva_ac():
    """Primer bloque de sim/bode_ac.txt (LTspice repite la curva en cada .step)."""
    puntos = []
    with open(ROOT / "sim" / "bode_ac.txt", encoding="latin-1") as fh:
        for linea in fh:
            if linea.startswith("Step Information") and puntos:
                break
            m = re.match(r"\s*([\d.eE+-]+)\s+\(([\d.eE+-]+)dB", linea)
            if m:
                puntos.append((float(m.group(1)), float(m.group(2))))
    return puntos


def interp_log(puntos, f):
    for (fa, ga), (fb, gb) in zip(puntos, puntos[1:]):
        if fa <= f <= fb:
            t = (math.log10(f) - math.log10(fa)) / (math.log10(fb) - math.log10(fa))
            return ga + t * (gb - ga)
    raise ValueError(f)


def main():
    f0 = 1 / (2 * math.pi * R * math.sqrt(C1 * C2))
    q = 0.5 * math.sqrt(C1 / C2)
    a = 1 - 1 / (2 * q * q)
    fc = f0 * math.sqrt(a + math.sqrt(a * a + 1))
    print(f"Teórico: f0 = {f0:.4f} Hz   Q = {q:.4f}   fc = {fc:.4f} Hz   k = f0/fc = {f0 / fc:.4f}")

    with open(ROOT / "data" / "barrido.csv", newline="", encoding="utf-8") as fh:
        filas = sorted(csv.DictReader(fh), key=lambda r: float(r["f_Hz"]))
    f = [float(r["f_Hz"]) for r in filas]
    g = [float(r["GdB_tran"]) for r in filas]
    gac = [float(r["GdB_ac"]) for r in filas]

    print(f"\n{'f (Hz)':>9}{'G tran':>11}{'G AC':>11}{'|H| teór.':>11}{'tran−AC':>10}{'tran−teór':>11}")
    for fi, gi, gai in zip(f, g, gac):
        gt = h_db(fi, f0, q)
        print(f"{fi:>9.4f}{gi:>11.4f}{gai:>11.4f}{gt:>11.4f}{gi - gai:>+10.4f}{gi - gt:>+11.4f}")
    dif = [abs(x - y) for x, y in zip(g, gac)]
    print(f"Diferencia tran−AC: máx {max(dif):.4f} dB, media {sum(dif) / len(dif):.4f} dB")

    objetivo = -20 * math.log10(math.sqrt(2))
    for (fa, ga), (fb, gb) in zip(zip(f, g), zip(f[1:], g[1:])):
        if ga >= objetivo > gb:
            fc_med = fa + (objetivo - ga) * (fb - fa) / (gb - ga)
            break
    print(f"\nfc medida (interpolación lineal entre {fa} y {fb} Hz): {fc_med:.4f} Hz"
          f"   error {abs(fc_med - fc) / fc * 100:.2f} %")

    print("\nPendientes (dB/década):")
    for fa, fb in ((50, 100), (100, 200), (200, 500), (500, 1000)):
        ga, gb = g[f.index(fa)], g[f.index(fb)]
        print(f"  {fa:>4} → {fb:<4} Hz: {(gb - ga) / math.log10(fb / fa):.2f}")

    ac = curva_ac()
    print("\nGanancia en frecuencias de interés (curva AC):")
    for fi, uso in ((40, "monitor de ECG"), (150, "ECG diagnóstico"), (500, "EMG de superficie")):
        gi = interp_log(ac, fi)
        print(f"  {fi:>4} Hz ({uso:<17}): {gi:8.4f} dB  = {10 ** (gi / 20):.4f}")

    c1_butter = 2 * C2
    f0_b = 1 / (2 * math.pi * R * math.sqrt(c1_butter * C2))
    print(f"\nButterworth con C2 = 100 nF: C1 = {c1_butter * 1e9:.0f} nF → fc = f0 = {f0_b:.2f} Hz")


if __name__ == "__main__":
    main()
