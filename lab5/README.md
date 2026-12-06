# IB III – Laboratorio 5: Cadena de acondicionamiento de ECG en LTspice

Instrumentación Biomédica III · Escuela Profesional de Ingeniería Biomédica · UNMSM

Grupo de Robles (G09) · R1 = R2 = 27 kΩ · frecuencia cardiaca asignada 92 lpm

Se simula en LTspice la cadena completa de acondicionamiento de un ECG: un electrodo entrega la señal cardiaca montada sobre una interferencia de red de 60 Hz y 2 Vpp en modo común, más un ruido de 1 kHz y 0,1 mV de amplitud. Un amplificador de instrumentación de tres amplificadores operacionales (Gd = 1010) rechaza el modo común y amplifica la señal diferencial; un filtro Sallen-Key pasa-bajos de segundo orden elimina el ruido de alta frecuencia. Se miden la amplitud del pico R, la atenuación del ruido y la frecuencia cardiaca recuperada.

## Objetivos

- Comprobar que la interferencia de 60 Hz, mil veces mayor que el ECG, se cancela por rechazo de modo común antes de amplificar.
- Verificar la ganancia diferencial de la cadena (Gd = 1010) sobre un pico R de 1 mV.
- Medir con la FFT la atenuación del ruido de 1 kHz que aporta el filtro del Laboratorio 4.
- Recuperar la frecuencia cardiaca a partir de los intervalos RR en la salida y contrastarla con la asignada.

## Fundamento en breve

| Concepto | Expresión |
|---|---|
| Ganancia diferencial (tres op-amps) | Gd = [1 + (R1a + R1b)/Rg] · (R3/R2) = 101 · 10 = 1010 |
| Filtro Sallen-Key pasa-bajos | H(s) = 1 / (1 + s·C2(R1+R2) + s²·R1R2C1C2) |
| Frecuencia natural y factor de calidad | f0 = 1/(2π√(R1R2C1C2)), Q = ½·√(C1/C2) |
| Retardo de grupo en continua | τ = 1/(Q·ω0) = C2·(R1+R2) |
| Frecuencia cardiaca | FC = 60 / RR promedio |

La etapa de entrada amplifica la señal diferencial y deja pasar el modo común con ganancia unitaria; la etapa restadora cancela el modo común siempre que R3a/R2a = R3b/R2b. El filtro actúa después, sobre la señal ya amplificada, y por eso su banda de paso determina cuánto del QRS sobrevive.

## Componentes del grupo G09

| Elemento | Valor |
|---|---|
| Rg | 200 Ω |
| R1a = R1b | 10 kΩ |
| R2a = R2b | 10 kΩ |
| R3a = R3b | 100 kΩ |
| R1 = R2 del filtro | 27 kΩ |
| C1 / C2 | 220 nF / 100 nF |
| Alimentación de los cuatro UniversalOpAmp2 | ±12 V |

## Resultados del informe

Mediciones de LTspice (`.tran 0 6 0 20u`, FFT de 1 a 6 s) según el [informe final](docs/informe/informe_laboratorio_5.pdf):

| Etapa | Magnitud | Valor | Criterio de la guía |
|---|---|---|---|
| A – Electrodos | V(inp) pico a pico | 2,000 V | ≈ 2 V |
| A – Electrodos | Pico R en V(inp) − V(inm) | 1,099 mV | 1,0–1,2 mV |
| B – Amplificador de instrumentación | Vmax_ina | 1,110 V | 1,05–1,15 V |
| B – Amplificador de instrumentación | Pico de 1 kHz en el espectro de V(ina) | −22,9 dB (valor eficaz) | pico aislado, sin 60 Hz |
| C – Filtro | Vmax_out | 0,952 V | 0,90–1,02 V |
| C – Filtro | Pico de 1 kHz en el espectro de V(out) | −78,2 dB | — |
| C – Filtro | Atenuación del ruido de 1 kHz (ina − out) | 55,2 dB (ventana rectangular) · 56,03 dB (Hann) | > 30 dB |
| C – Filtro | Picos R en V(out) | 1,1582 · 1,8104 · 2,4626 · 3,1147 · 3,7668 s | — |
| C – Filtro | RR promedio / frecuencia cardiaca | 0,6522 s / **92,0 lpm** | asignada 92 lpm (± 1 lpm) |
| C – Filtro | Vmax_out / (Gd · 1 mV) | 0,942 (−0,52 dB) | — |

- **La interferencia de red se elimina como modo común antes de amplificar.** Si se amplificara como el ECG (1 V · 1010) saturaría el amplificador; con resistencias al 1 % el CMRR sería de unos 89 dB y quedarían unos 36 mV de 60 Hz a la salida.
- **La diferencia de 0,8 dB en la atenuación a 1 kHz es de medición, no del circuito.** La FFT de LTspice usa ventana rectangular y la fuga espectral del ECG forma un piso de unos −96 dBV que se suma al pico de out; con ventana de Hann la atenuación es 56,03 dB, igual a la del Laboratorio 4.
- **El filtro redondea el QRS:** el pico R llega al 94,2 % de su valor y se retrasa unos 6 ms (retardo de grupo de 5,4 ms), sin cambiar los intervalos RR. Sirve para monitoreo y frecuencia cardiaca, pero no para ECG diagnóstico (banda de 150 Hz).
- **Digitalización:** el filtro atenúa 40 dB a partir de unos 398 Hz, así que la frecuencia de muestreo mínima es de unos 800 Hz (se recomienda 1–2 kHz).
- **Verificación en ngspice:** una reproducción independiente coincidió con LTspice en todas las magnitudes.

## Verificación con `analysis.py`

Filtro: f0 = 39,742 Hz · Q = 0,7416 · fc = 41,587 Hz · retardo de grupo 5,40 ms. Los valores de picos están en amplitud pico (dBV), por eso difieren en 3 dB de los del espectro de LTspice en valor eficaz.

| Magnitud | Valor |
|---|---|
| Pico R en V(inp) − V(inm) | 1,0990 mV |
| Vmax en V(ina) | 1,1100 V |
| Vmax en V(out) | 952,07 mV |
| Vmax_out / (Gd · 1 mV) | 0,9426 |
| Pico de 1 kHz en V(ina) | −19,91 dBV |
| Pico de 1 kHz en V(out) | −76,01 dBV |
| Atenuación del ruido de 1 kHz | −56,10 dB |
| RR promedio | 0,652175 s |
| Frecuencia cardiaca medida | 92,000 lpm (asignada 92) |

El pico R filtrado conserva el 94,26 % de su amplitud: el corte de 41,6 Hz es adecuado para un monitor de ECG (0,5–40 Hz) pero no para un ECG diagnóstico, que exige banda hasta 150 Hz.

## Cuestionario 1 — filtro notch de 60 Hz

`analysis.py` también reproduce el estudio del filtro rechaza-banda sobre este mismo ECG, sin interferencia añadida, de modo que toda diferencia respecto de la señal original es distorsión introducida por el filtro.

| Q | Ancho de banda | Timbrado en el segmento ST | Pérdida del pico R | Constante de tiempo |
|---|---|---|---|---|
| 1 | 60 Hz | 56,8 µV | 10,88 % | 5,3 ms |
| 2 | 30 Hz | 37,0 µV | 5,39 % | 10,6 ms |
| 5 | 12 Hz | 11,7 µV | 2,11 % | 26,5 ms |
| 20 | 3 Hz | 6,3 µV | 0,56 % | 106,1 ms |
| 50 | 1,2 Hz | 3,5 µV | 0,24 % | 265,3 ms |

Con Q = 1 el timbrado supera los 50 µV que la norma IEC 60601-2-25 admite en el segmento ST. Subir Q lo reduce, pero estrecha la muesca hasta volverla inútil ante desviaciones de la frecuencia de red: con Q = 20 una desviación de 1 Hz deja el rechazo en −5,1 dB, mientras que con Q = 1 todavía alcanza −29,5 dB.

## Estructura

```
sim/Lab5_G09.asc                      Esquemático de LTspice de la cadena completa (versión final: ruido de 1 kHz y directivas .meas)
sim/version_inicial_100kHz/           Primera versión del esquemático, con V_NOISE = SINE(0 0.1m 100k): .asc, .net, .log, .op.raw, .fft y .plt
data/ECG_G09.txt                      ECG sintético del grupo (6 s, 92 lpm, pico R de 1 mV)
docs/informe/informe_laboratorio_5.pdf   Informe final del grupo
analysis.py                           Verificación de la cadena, FFT, RR/FC y figuras
docs/capturas/                        Capturas de LTspice usadas como evidencia en el informe
docs/figuras/Fig_notch_60Hz_G09.png   Figura 11: red doble T y respuesta del notch
docs/figuras/Fig_notch_morfologia_G09.png   Figura 12: efecto del notch sobre el latido
```

Las capturas de `docs/capturas/` corresponden al esquemático (`fig2`), la señal de entrada (`fig3`), la salida del amplificador (`fig4`), su espectro (`fig5`), la comparación entrada-salida del filtro (`fig6`), el espectro de la salida (`fig7`) y el registro de las mediciones `.meas` (`fig8`).

## Reproducir

```bash
cd lab5
python analysis.py
```

Imprime todas las mediciones y regenera las dos figuras en `docs/figuras/`. Requiere `numpy`, `scipy` y `matplotlib`.

El cálculo no usa LTspice: interpola el archivo PWL igual que la fuente del simulador, aplica Gd = 1010 y la función de transferencia del Sallen-Key, y mide sobre la ventana de 1 a 6 s que pide la guía. Sirve como verificación independiente de los valores leídos con cursores en el simulador.

## Mediciones `.meas` del simulador

El esquemático trae las directivas `.meas` que reemplazaron la lectura con cursores. Los valores del simulador y los del recálculo coinciden:

| Magnitud | LTspice (`.meas`) | `analysis.py` |
|---|---|---|
| Vmax en V(ina) | 1,10989 V | 1,1100 V |
| Vmax en V(out) | 951,87 mV | 952,07 mV |
| Instantes de los picos R | 1,15815 · 1,81043 · 2,46259 · 3,11471 · 3,76685 s | 1,15815 · 1,81040 · 2,46260 · 3,11470 · 3,76685 s |
| Frecuencia cardiaca | 92,00004 lpm | 92,000 lpm |

Una salvedad sobre `rpk_diff`: el registro devuelve 1,0099 mV, pero `Vmax_ina / Gd` da 1,0989 mV y el recálculo coincide con esto último. La directiva conviene escribirla como `.meas TRAN Rpk_diff MAX V(inp,inm) FROM 1 TO 6`, con la forma de dos nodos, en lugar de la resta `V(inp)-V(inm)`.

## Versión inicial del esquemático (100 kHz)

En la primera versión del esquemático la fuente `V_NOISE` estaba configurada como `SINE(0 0.1m 100k)`, a 100 kHz en lugar del 1 kHz que pide la guía, y no tenía directivas `.meas`. Con ese error Vmax_ina salía 1,079 V y el espectro no mostraba el pico de 1 kHz. Sus archivos se conservan en [`sim/version_inicial_100kHz/`](sim/version_inicial_100kHz) como registro; los resultados del informe corresponden a la versión corregida, [`sim/Lab5_G09.asc`](sim/Lab5_G09.asc).

El archivo de formas de onda de esa corrida (`Lab5_G09.raw`, 1,9 GB) no se sube porque supera el límite de 100 MB por archivo de GitHub; se regenera abriendo el `.asc` en LTspice y simulando, con `ECG_G09.txt` en la misma carpeta.

## Pendiente

- `sim/Lab5_G09.cir` — netlist de ngspice usada en la verificación (citada en la Tabla S2 del informe)
