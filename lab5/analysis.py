# -*- coding: utf-8 -*-
"""
analysis.py — Laboratorio 5 de Instrumentacion Biomedica III (UNMSM)
Grupo de Robles (G09) · R1 = R2 = 27 kOhm · FC asignada 92 lpm

Verificacion independiente de la cadena simulada en LTspice y generacion de las
figuras del cuestionario. Reproduce fuera del simulador:

  ECG (PWL de ECG_G09.txt) + ruido de 1 kHz
      -> amplificador de instrumentacion de 3 AO, Gd = 1010
      -> filtro Sallen-Key pasa-bajos de 2.o orden (fc = 41,6 Hz)

Salidas
  - tabla de resultados por consola (picos, RR, FC, FFT a 1 kHz)
  - Fig_notch_60Hz_G09.png        (Figura 11 del informe)
  - Fig_notch_morfologia_G09.png  (Figura 12 del informe)

Uso:  python analysis.py [ruta/a/ECG_G09.txt]
Requiere: numpy, scipy, matplotlib
"""

import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy import signal

# ----------------------------------------------------------------------------
# Parametros del grupo
# ----------------------------------------------------------------------------
ROOT        = Path(__file__).resolve().parent
ARCHIVO_ECG = ROOT / "data" / "ECG_G09.txt"
DIR_FIGURAS = ROOT / "docs" / "figuras"
FC_ASIGNADA = 92.0        # lpm
GD          = 1010.0      # 101 (etapa de entrada) x 10 (etapa diferencial)
R_FILTRO    = 27e3        # R1 = R2 del Sallen-Key
C1, C2      = 220e-9, 100e-9
F_RUIDO     = 1000.0      # Hz
A_RUIDO     = 0.1e-3      # V de amplitud, referido a la entrada
FS          = 20000.0     # Hz de la reconstruccion (LTspice usa paso <= 20 us)
T_FIN       = 6.0         # s
VENTANA     = (1.0, 6.0)  # s, tramo de medicion que pide la guia

F_RED  = 60.0             # Hz, frecuencia de la red en el Peru
COLOR  = dict(gris="#404040", negro="#1a1a1a", azul="#1f4e79",
              rojo="#c0392b", verde="#2e7d32")


# ----------------------------------------------------------------------------
# Modelos
# ----------------------------------------------------------------------------
def sallen_key(R=R_FILTRO, c1=C1, c2=C2):
    """Pasa-bajos Sallen-Key de ganancia unitaria, R1 = R2 = R.

    H(s) = 1 / (1 + s*C2*(R1+R2) + s^2*R1*R2*C1*C2)
    """
    return [1.0], [R * R * c1 * c2, c2 * 2 * R, 1.0]


def parametros_filtro(R=R_FILTRO, c1=C1, c2=C2):
    f0 = 1.0 / (2 * np.pi * np.sqrt(R * R * c1 * c2))
    Q = 1.0 / (2 * np.pi * f0 * c2 * 2 * R)
    a = 1 - 1 / (2 * Q**2)
    fc = f0 * np.sqrt(a + np.sqrt(a**2 + 1))   # corte a -3 dB
    retardo = c2 * 2 * R                        # retardo de grupo en continua
    return f0, Q, fc, retardo


def notch(Q, f0=F_RED):
    """Rechaza-banda de 2.o orden: H(s) = (s^2 + w0^2)/(s^2 + (w0/Q)s + w0^2)."""
    w0 = 2 * np.pi * f0
    return [1.0, 0.0, w0**2], [1.0, w0 / Q, w0**2]


def aplicar_notch(x, Q, fs=FS):
    b, a = signal.bilinear(*notch(Q), fs=fs)
    return signal.lfilter(b, a, x)


def ganancia_db(num, den, f):
    _, h = signal.freqs(num, den, 2 * np.pi * np.atleast_1d(f))
    return 20 * np.log10(np.abs(h))


# ----------------------------------------------------------------------------
# Carga y reconstruccion de la cadena
# ----------------------------------------------------------------------------
def cargar_ecg(ruta):
    d = np.loadtxt(ruta)
    return d[:, 0], d[:, 1]


def construir_cadena(ruta=ARCHIVO_ECG):
    te, ve = cargar_ecg(ruta)
    t = np.arange(0.0, T_FIN, 1.0 / FS)
    ecg = np.interp(t, te, ve)                       # igual que la fuente PWL
    ruido = A_RUIDO * np.sin(2 * np.pi * F_RUIDO * t)
    v_dif = ecg + ruido                              # V(inp) - V(inm)
    ina = GD * v_dif                                 # salida del amplificador
    _, out, _ = signal.lsim(sallen_key(), ina, t)    # salida del filtro
    return t, ecg, v_dif, ina, out


def pico_fft(x, t, f_obj, ventana=VENTANA):
    """Amplitud del pico espectral en f_obj, en dBV, sobre el tramo pedido."""
    m = (t >= ventana[0]) & (t < ventana[1])
    y = x[m]
    w = np.hanning(len(y))
    Y = np.abs(np.fft.rfft(y * w)) / (w.sum() / 2)
    f = np.fft.rfftfreq(len(y), 1.0 / FS)
    k = np.argmin(np.abs(f - f_obj))
    amp = Y[max(k - 3, 0):k + 4].max()
    return 20 * np.log10(amp), amp


def medir(t, ecg, v_dif, ina, out):
    m = (t >= VENTANA[0]) & (t < VENTANA[1])
    res = {}
    res["pico_R_dif_mV"] = v_dif[m].max() * 1e3
    res["Vmax_ina_V"] = ina[m].max()
    res["Vmax_out_mV"] = out[m].max() * 1e3
    res["cociente"] = out[m].max() / (GD * 1e-3)

    fft_ina, _ = pico_fft(ina, t, F_RUIDO)
    fft_out, _ = pico_fft(out, t, F_RUIDO)
    res["fft_ina_dBV"] = fft_ina
    res["fft_out_dBV"] = fft_out
    res["atenuacion_dB"] = fft_out - fft_ina

    tt, oo = t[m], out[m]
    pk, _ = signal.find_peaks(oo, height=0.5)
    picos = tt[pk][:5]
    res["picos_R_s"] = picos
    res["RR_s"] = np.diff(picos)
    rr = (picos[4] - picos[0]) / 4.0
    res["RR_prom_s"] = rr
    res["FC_lpm"] = 60.0 / rr
    res["error_FC_pct"] = (60.0 / rr - FC_ASIGNADA) / FC_ASIGNADA * 100
    return res


def barrido_notch(ecg, t, lista_Q):
    """Timbrado en el segmento ST y perdida del pico R para cada Q."""
    pk, _ = signal.find_peaks(ecg, height=0.5e-3)
    iR = pk[3]
    tr = (t - t[iR]) * 1e3                     # ms respecto del pico R
    st = (tr > 40) & (tr < 120)                # segmento ST
    qrs = (tr > -60) & (tr < 60)
    filas = []
    for Q in lista_Q:
        y = aplicar_notch(ecg, Q)
        timbrado = np.max(np.abs(y[st] - ecg[st])) * 1e6          # uV
        perdida = (1 - y[qrs].max() / ecg[qrs].max()) * 100       # %
        filas.append((Q, F_RED / Q, timbrado, perdida, 2 * Q / (2 * np.pi * F_RED) * 1e3))
    return np.array(filas), tr


# ----------------------------------------------------------------------------
# Figura 11 — el filtro notch
# ----------------------------------------------------------------------------
def figura_notch(nombre=None):
    nombre = str(nombre or DIR_FIGURAS / "Fig_notch_60Hz_G09.png")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 220})
    fig = plt.figure(figsize=(9.4, 3.5))
    ax = fig.add_axes([0.01, 0.02, 0.41, 0.92])
    ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(-0.3, 6.2)
    g = COLOR["gris"]

    def res_h(x, y, w=1.15, h=0.36, lab=""):
        ax.add_patch(Rectangle((x, y - h / 2), w, h, fill=False, lw=1.1, ec=g))
        ax.text(x + w / 2, y + h / 2 + 0.24, lab, ha="center", va="bottom", fontsize=9)

    def res_v(x, y, h=1.15, w=0.36, lab=""):
        ax.add_patch(Rectangle((x - w / 2, y - h), w, h, fill=False, lw=1.1, ec=g))
        ax.text(x + w / 2 + 0.18, y - h / 2, lab, ha="left", va="center", fontsize=9)

    def cap_v(x, y, lab="", gap=0.24, ln=0.45):
        ax.plot([x - ln, x + ln], [y, y], color=g, lw=1.4)
        ax.plot([x - ln, x + ln], [y - gap, y - gap], color=g, lw=1.4)
        ax.text(x + ln + 0.15, y - gap / 2, lab, ha="left", va="center", fontsize=9)

    def cap_h(x, y, lab="", gap=0.24, ln=0.45):
        ax.plot([x, x], [y - ln, y + ln], color=g, lw=1.4)
        ax.plot([x + gap, x + gap], [y - ln, y + ln], color=g, lw=1.4)
        ax.text(x + gap / 2, y + ln + 0.16, lab, ha="center", va="bottom", fontsize=9)

    def wire(pts):
        p = np.array(pts); ax.plot(p[:, 0], p[:, 1], color=g, lw=1.1)

    def tierra(x, y):
        ax.plot([x, x], [y, y - 0.36], color=g, lw=1.1)
        for i, w in enumerate([0.34, 0.21, 0.09]):
            ax.plot([x - w, x + w], [y - 0.36 - 0.12 * i] * 2, color=g, lw=1.1)

    # rama superior: R - R con 2C a tierra
    wire([(0.8, 5.2), (1.6, 5.2)]); res_h(1.6, 5.2, lab="R"); wire([(2.75, 5.2), (4.3, 5.2)])
    res_h(4.3, 5.2, lab="R"); wire([(5.45, 5.2), (8.8, 5.2)])
    ax.plot(3.52, 5.2, "o", ms=3.4, color=g)
    wire([(3.52, 5.2), (3.52, 4.55)]); cap_v(3.52, 4.55, lab="2C")
    wire([(3.52, 4.31), (3.52, 4.05)]); tierra(3.52, 4.05)
    # rama inferior: C - C con R/2 a tierra
    wire([(0.8, 2.6), (1.75, 2.6)]); cap_h(1.75, 2.6, lab="C"); wire([(1.99, 2.6), (4.5, 2.6)])
    cap_h(4.5, 2.6, lab="C"); wire([(4.74, 2.6), (8.8, 2.6)])
    ax.plot(3.3, 2.6, "o", ms=3.4, color=g)
    wire([(3.3, 2.6), (3.3, 2.15)]); res_v(3.3, 2.15, lab="R/2")
    wire([(3.3, 1.0), (3.3, 0.78)]); tierra(3.3, 0.78)
    # puertos
    wire([(0.8, 5.2), (0.8, 2.6)]); wire([(8.8, 5.2), (8.8, 2.6)])
    wire([(0.8, 3.9), (0.15, 3.9)]); wire([(8.8, 3.9), (9.6, 3.9)])
    ax.plot([0.8], [3.9], "o", ms=3.4, color=g); ax.plot([8.8], [3.9], "o", ms=3.4, color=g)
    ax.text(0.1, 4.15, "$V_{in}$", ha="left", fontsize=10)
    ax.text(9.6, 4.15, "$V_{out}$", ha="right", fontsize=10)
    ax.text(5.0, 6.0, "(a) Red doble T (twin-T) sintonizada a 60 Hz",
            ha="center", fontsize=9.5, weight="bold")
    ax.text(6.6, 1.5, r"$f_0=\dfrac{1}{2\pi RC}$", ha="center", fontsize=10)

    ax2 = fig.add_axes([0.52, 0.17, 0.46, 0.70])
    f = np.linspace(0, 150, 6000)
    for Q, col in [(1, COLOR["rojo"]), (5, COLOR["azul"]), (20, COLOR["verde"])]:
        ax2.plot(f, ganancia_db(*notch(Q), f + 1e-9), color=col, lw=1.6,
                 label=f"Q = {Q}   (BW = {F_RED/Q:.0f} Hz)")
    ax2.axvline(F_RED, color="k", lw=0.7, ls=":")
    ax2.annotate("60 Hz", xy=(60, 1.2), xytext=(72, 1.0), fontsize=8.5,
                 arrowprops=dict(arrowstyle="-", lw=0.6, color="k"))
    ax2.set_ylim(-40, 4); ax2.set_xlim(0, 150)
    ax2.set_xlabel("Frecuencia (Hz)"); ax2.set_ylabel("|H(f)| (dB)")
    ax2.set_title("(b) Respuesta en frecuencia dentro de la banda del ECG",
                  fontsize=9.5, weight="bold", loc="left")
    ax2.grid(alpha=.3, lw=.5); ax2.legend(fontsize=8.5, frameon=False, loc="lower left")
    fig.savefig(nombre, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return nombre


# ----------------------------------------------------------------------------
# Figura 12 — efecto sobre la morfologia
# ----------------------------------------------------------------------------
def figura_morfologia(t, ecg, nombre=None):
    nombre = str(nombre or DIR_FIGURAS / "Fig_notch_morfologia_G09.png")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 220})
    y1, y20 = aplicar_notch(ecg, 1), aplicar_notch(ecg, 20)
    pk, _ = signal.find_peaks(ecg, height=0.5e-3)
    tr = (t - t[pk[3]]) * 1e3
    m = (tr > -280) & (tr < 420)
    z = (tr > -60) & (tr < 280)
    st = (tr > 40) & (tr < 120)
    r1 = np.max(np.abs(y1[st] - ecg[st])) * 1e6
    r20 = np.max(np.abs(y20[st] - ecg[st])) * 1e6
    qrs = (tr > -60) & (tr < 60)
    perdida1 = (1 - y1[qrs].max() / ecg[qrs].max()) * 100

    fig, axs = plt.subplots(1, 3, figsize=(12.6, 3.6))
    fig.subplots_adjust(wspace=0.32, left=0.05, right=0.985, bottom=0.17, top=0.86)

    a = axs[0]
    a.plot(tr[m], ecg[m] * 1e3, color=COLOR["negro"], lw=1.6, label="ECG original")
    a.plot(tr[m], y1[m] * 1e3, color=COLOR["rojo"], lw=1.2, label="con notch Q = 1")
    a.plot(tr[m], y20[m] * 1e3, color=COLOR["verde"], lw=1.0, ls="--", label="con notch Q = 20")
    a.set_xlabel("Tiempo respecto del pico R (ms)"); a.set_ylabel("Amplitud (mV)")
    a.set_title("(a) Latido completo", fontsize=9.5, weight="bold", loc="left")
    a.legend(fontsize=8, frameon=False, loc="upper right"); a.grid(alpha=.3, lw=.5)
    ins = a.inset_axes([0.08, 0.30, 0.31, 0.38])
    w = (tr > -14) & (tr < 14)
    ins.plot(tr[w], ecg[w] * 1e3, color=COLOR["negro"], lw=1.4)
    ins.plot(tr[w], y1[w] * 1e3, color=COLOR["rojo"], lw=1.1)
    ins.plot(tr[w], y20[w] * 1e3, color=COLOR["verde"], lw=1.0, ls="--")
    ins.set_xlim(-12, 12); ins.set_ylim(0.84, 1.03); ins.tick_params(labelsize=6.5)
    ins.set_title(f"pico R: {-perdida1:.1f} % con Q = 1", fontsize=6.6, pad=2)
    for sp in ("top", "right"):
        ins.spines[sp].set_visible(True)
    ins.grid(alpha=.25, lw=.4)

    b = axs[1]
    b.axhspan(-50, 50, color="#e8f0e8", zorder=0)
    b.axvspan(40, 120, color="#f2e9d8", alpha=.8, zorder=0)
    b.plot(tr[z], (y1[z] - ecg[z]) * 1e6, color=COLOR["rojo"], lw=1.3,
           label=f"Q = 1   ({r1:.1f} µV)".replace(".", ","))
    b.plot(tr[z], (y20[z] - ecg[z]) * 1e6, color=COLOR["verde"], lw=1.3,
           label=f"Q = 20  ({r20:.1f} µV)".replace(".", ","))
    for s in (50, -50):
        b.axhline(s, color=COLOR["verde"], lw=0.9, ls=":")
    b.text(276, 54, "límite IEC 60601-2-25: ±50 µV", ha="right", fontsize=8, color=COLOR["verde"])
    b.text(80, -118, "segmento ST", ha="center", fontsize=8, color="#8a6d3b")
    b.set_ylim(-130, 80)
    b.set_xlabel("Tiempo respecto del pico R (ms)"); b.set_ylabel("Error introducido (µV)")
    b.set_title("(b) Timbrado sobre el segmento ST", fontsize=9.5, weight="bold", loc="left")
    b.legend(fontsize=8, frameon=False, loc="lower right"); b.grid(alpha=.3, lw=.5)

    c = axs[2]
    Qs = np.array([1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30, 50])
    filas, _ = barrido_notch(ecg, t, Qs)
    c.semilogx(filas[:, 0], filas[:, 2], "o-", color=COLOR["rojo"], lw=1.5, ms=4,
               label="timbrado en ST (µV)")
    c.axhline(50, color=COLOR["verde"], lw=1.0, ls=":")
    c.text(50, 52, "50 µV (IEC)", fontsize=8, color=COLOR["verde"], ha="right")
    c.set_xlabel("Factor de calidad Q del notch")
    c.set_ylabel("Timbrado en ST (µV)", color=COLOR["rojo"])
    c.tick_params(axis="y", colors=COLOR["rojo"]); c.set_ylim(0, 65)
    c2 = c.twinx(); c2.spines["top"].set_visible(False)
    c2.semilogx(filas[:, 0], filas[:, 3], "s--", color=COLOR["azul"], lw=1.3, ms=3.5)
    c2.set_ylabel("Pérdida del pico R (%)", color=COLOR["azul"])
    c2.tick_params(axis="y", colors=COLOR["azul"]); c2.set_ylim(0, 12)
    c.set_title("(c) Compromiso entre ancho y distorsión", fontsize=9.5, weight="bold", loc="left")
    c.set_xticks([1, 2, 5, 10, 20, 50]); c.set_xticklabels(["1", "2", "5", "10", "20", "50"])
    c.grid(alpha=.3, lw=.5)
    c.plot([], [], "s--", color=COLOR["azul"], ms=3.5, label="pérdida del pico R (%)")
    c.legend(fontsize=8, frameon=False, loc="upper right")
    fig.savefig(nombre, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return nombre


# ----------------------------------------------------------------------------
def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else ARCHIVO_ECG
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    t, ecg, v_dif, ina, out = construir_cadena(ruta)
    f0, Q, fc, retardo = parametros_filtro()

    print("=" * 68)
    print("Laboratorio 5 — Grupo G09 (Robles) — verificacion independiente")
    print("=" * 68)
    print(f"Archivo de ECG        : {ruta}")
    print(f"Ganancia diferencial  : Gd = {GD:.0f}")
    print(f"Filtro Sallen-Key     : f0 = {f0:.4f} Hz   Q = {Q:.4f}   "
          f"fc = {fc:.4f} Hz   retardo de grupo = {retardo*1e3:.2f} ms")
    for f in (20, 40, 60, 150, 500, 1000):
        print(f"    |H({f:>4} Hz)| = {ganancia_db(*sallen_key(), f)[0]:7.2f} dB")

    r = medir(t, ecg, v_dif, ina, out)
    print("\n--- Mediciones en la ventana 1-6 s ---")
    print(f"Pico R en V(inp)-V(inm) : {r['pico_R_dif_mV']:.4f} mV")
    print(f"Vmax en V(ina)          : {r['Vmax_ina_V']:.4f} V")
    print(f"Vmax en V(out)          : {r['Vmax_out_mV']:.3f} mV")
    print(f"Vmax_out / (Gd x 1 mV)  : {r['cociente']:.4f}")
    print(f"Pico de 1 kHz en ina    : {r['fft_ina_dBV']:.2f} dBV")
    print(f"Pico de 1 kHz en out    : {r['fft_out_dBV']:.2f} dBV")
    print(f"Atenuacion del ruido    : {r['atenuacion_dB']:.2f} dB")
    print("Instantes de los picos R: " +
          "  ".join(f"{x:.6f}" for x in r["picos_R_s"]))
    print("Intervalos RR (s)       : " +
          "  ".join(f"{x:.6f}" for x in r["RR_s"]))
    print(f"RR promedio             : {r['RR_prom_s']:.6f} s")
    print(f"Frecuencia cardiaca     : {r['FC_lpm']:.3f} lpm "
          f"(asignada {FC_ASIGNADA:.0f}, error {r['error_FC_pct']:+.3f} %)")

    print("\n--- Cuestionario 1: notch de 60 Hz sobre el ECG del grupo ---")
    filas, _ = barrido_notch(ecg, t, [1, 2, 3, 5, 10, 20, 50])
    print(f"{'Q':>4} {'BW (Hz)':>9} {'timbrado ST (uV)':>18} "
          f"{'perdida pico R (%)':>20} {'tau (ms)':>10}")
    for q, bw, tim, per, tau in filas:
        print(f"{q:>4.0f} {bw:>9.1f} {tim:>18.1f} {per:>20.2f} {tau:>10.1f}")

    print("\n--- Figuras ---")
    print("  " + figura_notch())
    print("  " + figura_morfologia(t, ecg))


if __name__ == "__main__":
    main()
