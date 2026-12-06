# IB III – Laboratorio 4: Filtro activo pasa-bajos Sallen-Key para el filtrado de bioseñales

Instrumentación Biomédica III · Escuela Profesional de Ingeniería Biomédica · UNMSM

Grupo de Robles (G09) · R1 = R2 = 27 kΩ · modalidad: simulación en LTspice

Se obtiene en LTspice la respuesta en frecuencia de un filtro activo pasa-bajos **Sallen-Key de segundo orden y ganancia unitaria** (R1 = R2 = 27 kΩ, C1 = 220 nF, C2 = 100 nF). La ganancia se mide punto a punto con análisis transitorio en once frecuencias entre 10 Hz y 1 kHz, se contrasta con el análisis AC y se evalúa si el filtro sirve para ECG de monitoreo, ECG diagnóstico y EMG de superficie.

## Objetivos

- Calcular la frecuencia natural f0, el factor de calidad Q y la frecuencia de corte teórica fc con la resistencia asignada al grupo (Etapa A).
- Medir la ganancia en once frecuencias entre 10 Hz y 1 kHz con una senoidal de 1 Vpp (Etapa B).
- Construir la curva de ganancia en dB, determinar la fc medida y verificarla con el análisis AC (Etapa C).

## Fundamento en breve

| Concepto | Expresión |
|---|---|
| Función de transferencia (2.º orden) | H(s) = ω0² / (s² + (ω0/Q)·s + ω0²) |
| Frecuencia natural (R1 = R2 = R) | f0 = 1 / (2π·R·√(C1·C2)) |
| Factor de calidad (ganancia unitaria) | Q = ½·√(C1 / C2) |
| Frecuencia de −3 dB | fc = f0·√[a + √(a² + 1)], con a = 1 − 1/(2Q²) |
| Ganancia medida | G = Vout,pp / Vin,pp · GdB = 20·log10(G) |
| Pendiente asintótica | −20 dB/década por polo → −40 dB/década |

C1 une el punto medio de las resistencias con la salida y aporta la realimentación positiva que permite Q > 0,5; C2 va de la entrada no inversora a tierra. La relación C1/C2 fija la forma de la respuesta y R desplaza la frecuencia sin cambiar Q. Con Q = 1/√2 la respuesta es Butterworth (fc = f0).

## Estructura

```
data/barrido.csv                         Vin,pp, Vout,pp, G y GdB del transitorio y GdB de la curva AC en las 11 frecuencias (Tabla 3)
analysis.py                              f0, Q y fc teóricos, fc interpolada, pendientes, comparación tran / AC / teórico y ganancia a 40, 150 y 500 Hz
sim/Lab4_G09.asc                         Esquemático de LTspice con las etapas A, B y C, fuentes y directivas
sim/bode_ac.txt                          Curva del análisis AC exportada como texto (.ac dec 100 1 10k)
sim/Lab4_G09.log                         Registro de LTspice
sim/Lab4_G09.raw, .op.raw, .db           Formas de onda, punto de operación y base de datos generados por LTspice
sim/Lab4_G09_10HZ.plt, _83HZ.plt         Configuración de las gráficas de entrada y salida a 10 Hz y 83 Hz
sim/Lab4_G09_BODE C.plt                  Configuración del diagrama de Bode (Etapa C)
docs/informe/informe_laboratorio_4.pdf   Informe final del grupo
```

## Circuito

El esquemático [`sim/Lab4_G09.asc`](sim/Lab4_G09.asc) contiene tres copias del mismo filtro, una por etapa, alimentadas con ±12 V y con el op-amp `UniversalOpAmp2`:

| Etapa | Entrada → salida | Fuente | Análisis |
|---|---|---|---|
| A | `VA_IN` → `VA_OUT` | V1 = `SINE(0 0.5 83.1742)` | Formas de onda (2·fc) |
| B | `VB_IN` → `VB_OUT` | V2 = `SINE(0 0.5 {f})` | Barrido transitorio con `.step param f` y `.meas` |
| C | `VC_IN` → `VC_OUT` | V3 = `AC 1` | `.ac dec 100 1 10k` |

> En el `.asc` el capacitor de realimentación (220 nF) está rotulado **C2** y el capacitor a tierra (100 nF) **C1**, al revés de la notación de la guía que usa el informe y este README (C1 = 220 nF, C2 = 100 nF). El circuito es el mismo.

## Procedimiento

1. **Etapa A – Cálculo teórico.** Con R = 27 kΩ, C1 = 220 nF y C2 = 100 nF se calcularon f0, Q y fc, y se verificaron con la calculadora de Wilaeba Electrónica (modos Usuario y Butterworth). De fc salen las cuatro frecuencias propias del grupo: 0,5·fc, 0,9·fc, 1,1·fc y 2·fc.
2. **Etapa B – Barrido transitorio.** Senoidal de 1 Vpp en `VB_IN` con `.step param f list 10 20 50 100 200 500 1000 20.7955 37.42839 45.74581 83.1742`, `.tran 0 {max(0.2, 20/f)} 0 {1/(100*f)}` y medición de Vin,pp y Vout,pp en los últimos 5 ciclos, ya en régimen permanente:
   ```
   .meas TRAN Vin_pp PP V(VB_IN) FROM {max(0.2, 20/f) - 5/f} TO {max(0.2, 20/f)}
   .meas TRAN Vout_pp PP V(VB_OUT) FROM {max(0.2, 20/f) - 5/f} TO {max(0.2, 20/f)}
   .meas TRAN G PARAM Vout_pp/Vin_pp
   .meas TRAN GdB PARAM 20*log10(G)
   ```
3. **Etapa C – Curva AC.** Fuente con amplitud AC de 1 V y `.ac dec 100 1 10k`; la curva se exportó como texto (`bode_ac.txt`) y se graficó junto con los once puntos del transitorio.

## Resultados

Datos en [`data/`](data). Resultados reproducidos con `analysis.py`:

```bash
python analysis.py
```

### Parámetros teóricos (Etapa A)

| R | f0 | Q | fc teórica | k = f0 / fc |
|---|---|---|---|---|
| 27 kΩ | 39,7416 Hz | 0,7416 | 41,5871 Hz | 0,9556 |

| Calculadora Wilaeba | Q | k | R | C2 |
|---|---|---|---|---|
| Modo Usuario | 0,7416 | 0,9556 | 27,00 kΩ | 100,0 nF |
| Butterworth | 0,7071 | 1 | 24,60 kΩ | 110,0 nF |

### Barrido en frecuencia (Etapas B y C)

| f (Hz) | Vin,pp (V) | Vout,pp (V) | G | GdB transitorio | GdB curva AC |
|---|---|---|---|---|---|
| 10 | 0,999973 | 1,003322 | 1,003349 | +0,0290 | +0,0318 |
| 20 | 0,999700 | 0,990907 | 0,991205 | −0,0767 | −0,0789 |
| 20,7955 (0,5·fc) | 0,999836 | 0,987131 | 0,987293 | −0,1111 | −0,1091 |
| 37,4284 (0,9·fc) | 0,999970 | 0,783734 | 0,783758 | −2,1164 | −2,1114 |
| 45,7458 (1,1·fc) | 0,999619 | 0,630217 | 0,630457 | −4,0069 | −4,0054 |
| 50 | 0,999901 | 0,556913 | 0,556968 | −5,0834 | −5,0762 |
| 83,1742 (2·fc) | 0,999998 | 0,226950 | 0,226950 | −12,8814 | −12,8757 |
| 100 | 0,999527 | 0,158058 | 0,158132 | −16,0196 | −16,0139 |
| 200 | 0,999784 | 0,039561 | 0,039569 | −28,0528 | −28,0470 |
| 500 | 0,999559 | 0,006316 | 0,006319 | −43,9867 | −43,9842 |
| 1000 | 0,999612 | 0,001578 | 0,001579 | −56,0329 | −56,0290 |

### Frecuencia de corte, pendiente y bioseñales

| Magnitud | Valor | Referencia |
|---|---|---|
| fc medida (interpolación lineal en −3,01 dB entre 0,9·fc y 1,1·fc) | **41,36 Hz** | 41,59 Hz teórica |
| Error de fc | **0,54 %** | criterio < 3 % |
| Pendiente entre 500 Hz y 1 kHz | **−40,02 dB/década** | −40 dB/década |
| Diferencia transitorio – AC | máx. 0,0072 dB (50 Hz), media 0,0040 dB | criterio < 0,2 dB |

| f | Ganancia (curva AC) | Banda | ¿Adecuado? |
|---|---|---|---|
| 40 Hz | −2,65 dB (0,737) | Monitor de ECG (≈ 0,67–40 Hz) | **Sí** |
| 150 Hz | −23,04 dB (0,071) | ECG diagnóstico (0,05–150 Hz) | No (haría falta fc ≥ 150 Hz) |
| 500 Hz | −43,98 dB (0,006) | EMG de superficie (≈ 20–500 Hz) | No (haría falta fc ≈ 500 Hz y un pasa-altos) |

**Lo que se observó:**

- **El filtro es prácticamente Butterworth.** Con Q = 0,7416 (frente a 0,7071) el modelo predice un realce de solo +0,036 dB cerca de 12 Hz, que explica los +0,03 dB a 10 Hz, y fc queda 4,6 % por encima de f0. Para un Butterworth exacto con C2 = 100 nF bastaría C1 = 200 nF (fc = f0 = 41,68 Hz), o conservar C1 = 220 nF con C2 = 110 nF.
- **El transitorio reproduce el análisis AC.** Los once puntos difieren de la curva AC y del modelo teórico |H(f)| en menos de 0,008 dB, aun a 1 kHz, donde Vout,pp es de solo 1,58 mV. Las pequeñas diferencias se deben al paso de tiempo, a la ventana de medición, al integrador y a la resolución de lectura.
- **La fc medida queda 0,54 % por debajo de la teórica por el método, no por la simulación.** Entre 37 y 46 Hz la curva en dB es cóncava y la recta de interpolación cruza −3 dB un poco antes; con los datos de la curva AC se obtiene 41,38 Hz.
- **La pendiente tiende a −40 dB/década.** Entre 50 y 100 Hz vale −36,33 (zona de transición); desde unos 100 Hz (≈ 2,4·fc) ya difiere de −40 en menos de 0,1 dB/década.
- **La red eléctrica casi no se atenúa:** −5,08 dB a 50 Hz y unos −7,6 dB a 60 Hz, por lo que hace falta además rechazo de modo común o un filtro notch.

**Conclusión.** El filtro Sallen-Key con R = 27 kΩ tiene fc = 41,4 Hz (0,54 % de error) y pendiente de −40 dB/década, como corresponde a dos polos. Sirve como pasa-bajos de un monitor de ECG, pero atenúa demasiado a 150 y 500 Hz para ECG diagnóstico o EMG de superficie. Para esas aplicaciones habría que reescalar R o los capacitores manteniendo C1/C2, o subir el orden: un Butterworth con fc = 150 Hz que atenúe 40 dB a 500 Hz necesita orden 4 (dos etapas Sallen-Key en cascada).

## Referencias

- Analog Devices. (2022). *CTSD precision ADCs — Part 3: Inherent alias rejection made possible*. Analog Dialogue.
- Franco, S. (2015). *Design with operational amplifiers and analog integrated circuits* (4.ª ed.). McGraw-Hill Education.
- Hermens, H. J., Freriks, B., Disselhorst-Klug, C., y Rau, G. (2000). Development of recommendations for SEMG sensors and sensor placement procedures. *Journal of Electromyography and Kinesiology, 10*(5), 361–374.
- Karki, J. (2002). *Analysis of the Sallen-Key architecture* (SLOA024B). Texas Instruments.
- Kligfield, P., et al. (2007). Recommendations for the standardization and interpretation of the electrocardiogram: Part I. *Circulation, 115*(10), 1306–1324.
- Laiton, W. (2017). *Filtro pasa bajos activo de 2do orden Sallen Key*. Wilaeba Electrónica. https://wilaebaelectronica.blogspot.com/2017/01/filtro-pasa-bajos-activo-de-2do-orden-sallen-key.html
- Pallás-Areny, R., y Webster, J. G. (1999). *Analog signal processing*. John Wiley & Sons.
- Texas Instruments. (2015). *ADS129x low-power, 8-channel, 24-bit analog front-end for biopotential measurements* (SBAS459K).
- Texas Instruments. (2023). *Active low-pass filter design* (SLOA049D).
- Webster, J. G. (Ed.). (2010). *Medical instrumentation: Application and design* (4.ª ed.). John Wiley & Sons.
