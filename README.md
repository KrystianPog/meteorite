# Meteorite – asteroid impact effects on a map

A desktop app that shows the estimated effects of an asteroid impact on an interactive map: crater size and depth, the zones of thermal burns around the fireball, and whether the object explodes in the air instead of making a crater.

<p align="center">
    <img src="docs/gifs/demo.gif" width="720" alt="Meteor demo: dropping an impactor on the map and switching between crater and thermal views">
    <br><em>Dropping an impactor on the map and switching between the crater and thermal views.</em>
</p>

The physics is a Python implementation of the *Earth Impact Effects Program*:

> Collins G. S., Melosh H. J., Marcus R. A. (2005), *Earth Impact Effects Program: A Web-based computer program for calculating the regional environmental consequences of a meteoroid impact on Earth*, Meteoritics & Planetary Science 40(6), 817–840 (with the 2013 errata and improvements).

## Features

- Pick any place on the map (right click → **Drop meteorite**) and see the effects drawn as circles with true ground distances.
- Two display modes: **crater size** (with a depth legend) and **thermal effects** (1st, 2nd and 3rd degree burn zones).
- Detects **airbursts**: objects that break up in the atmosphere form no crater, and the legend shows the burst altitude instead.
- Several impacts can be placed on one map; switching the mode redraws all of them.
- Live input validation (invalid fields get a red border) with clear error messages.
- Address search, three map styles (OpenStreetMap, Google map, Google satellite) and light / dark / system appearance.

## Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
```

`tkinter` ships with Python on Windows and macOS. On Debian/Ubuntu install it separately:
`sudo apt install python3-tk`.

`tkintermapview` **1.32 or newer** is required (see [Troubleshooting](#troubleshooting)).

## Running

```bash
python main.py
```

## Usage

1. Fill in the four fields on the left:

    | Field            | Unit    | Allowed range             | Notes                                                |
    |------------------|---------|---------------------------|------------------------------------------------------|
    | Object diameter  | m       | above 0, up to 1,000,000  | impactor diameter                                    |
    | Object density   | kg/m³   | 100 – 20,000              | stone 2000–3000, iron $\approx$ 8000, comet 500–1500 |
    | Entry velocity   | km/s    | 11 – 72                   | speed at the top of the atmosphere                   |
    | Impact angle     | degrees | above 0, up to 90         | measured from horizontal, 90 = vertical              |

    Fields are validated as you type: an invalid value turns the border red. A comma is accepted as a decimal separator.

    <p align="center">
        <img src="docs/gifs/validation.gif" width="640" alt="Input validation: invalid values get a red border and an error message">
        <br><em>Invalid values turn the border red; dropping a meteor lists what needs fixing.</em>
    </p>

2. Right-click on the map and choose **Drop meteorite**. If a field is empty or invalid, an "Invalid input" message lists the problems and nothing is dropped.
3. Choose what to show in **Show**:
    - **Crater size** – three concentric circles at 100 %, 66 % and 33 % of the crater radius. The legend (**Depth**) gives the depth range of each zone, measured from the rim and assuming a parabolic bowl.

    <p align="center">
        <img src="docs/gifs/crater-mode.gif" width="640" alt="Crater size mode with three concentric circles and a depth legend">
        <br><em>Crater size mode: three circles and the depth legend.</em>
    </p>

    - **Thermal effects** – burn zones (**Burns** in the legend): yellow = 1st degree, orange = 2nd, red = 3rd.

    <p align="center">
        <img src="docs/gifs/thermal-mode.gif" width="640" alt="Thermal effects mode showing yellow, orange and red burn zones">
        <br><em>Thermal effects mode: 1st, 2nd and 3rd degree burn zones.</em>
    </p>

4. **Clear map** removes all impacts. The legend always describes the last impact.
5. Use the search box and **Search** to jump to an address, **Map style** to switch between OpenStreetMap, Google map and Google satellite, and **Appearance** to choose Light, Dark or System.

    <p align="center">
        <img src="docs/gifs/search-and-maps.gif" width="640" alt="Searching for an address, changing the map style and the appearance mode">
        <br><em>Address search, map styles and appearance modes.</em>
   </p>

For an airburst the legend reads "none (airburst at X km altitude)" (crater mode) or "not calculated (airburst at X km altitude)" (thermal mode). For impacts slower than 15 km/s at the ground the thermal legend reads "none (v < 15 km/s)".

<p align="center">
    <img src="docs/gifs/airburst.gif" width="640" alt="Airburst: no crater is drawn and the legend shows the burst altitude">
    <br><em>An airburst (75 m, 2000 kg/m³, 17 km/s): no crater, the legend shows the burst altitude.</em>
</p>

### Example inputs

| Scenario                  | Diameter | Density | Speed | Angle | Result                                                                      |
|---------------------------|----------|---------|-------|-------|-----------------------------------------------------------------------------|
| Barringer-type iron       | 40       | 8000    | 20    | 45    | crater $\approx$ 1.2 km; slowed to $\approx$ 10.5 km/s, so no thermal zones |
| Tunguska-like airburst    | 75       | 2000    | 17    | 45    | airburst at $\approx$ 4.7 km, no crater                                     |
| Small stony asteroid      | 20       | 3000    | 20    | 45    | airburst at $\approx$ 20.6 km                                               |
| 100 m stony asteroid      | 100      | 3000    | 20    | 45    | reaches the ground, crater $\approx$ 1.6 km wide, $\approx$ 330 m deep      |
| Ries-type                 | 1750     | 2700    | 20    | 45    | crater $\approx$ 25 km, burn zones out to $\approx$ 330–420 km              |

## How it works

Everything is computed from the four inputs plus a fixed target (sedimentary rock, 2500 kg/m³; change `App.TARGET_DENSITY` for crystalline rock, 2750). Equation numbers refer to the article.

**1. Atmospheric entry** (`calc_impact_velocity`) – Eq. 8–12 and 15–20. The object is slowed by drag in an exponential atmosphere (scale height 8 km). If the stagnation pressure exceeds its strength it breaks up and spreads like a pancake (limit: 7× its diameter).

- If that limit is reached above the ground, it is an **airburst**: no crater and no thermal zones are computed, and the burst altitude is shown.
- The surface speed is never lower than the terminal velocity (for airburst remnants: of a half-diameter fragment).

**2. Crater** (`calc_crater_dimensions`) – Eq. 21–27 and 48:

| Quantity                       | Formula                                                       |
|--------------------------------|---------------------------------------------------------------|
| Transient crater D_tc          | `1.161 (ρ_i/ρ_t)^(1/3) L^0.78 v^0.44 g^-0.22 sin^(1/3)θ`      |
| Simple crater (D_tc < 2.56 km) | `D_fr = 1.25 D_tc`, depth `d_tc + h_fr − t_br` (breccia lens) |
| Complex crater                 | `D_fr = 1.17 D_tc^1.13 / D_c^0.13`, D_c = 3.2 km              |
| Complex crater depth           | `0.294 D_fr^0.301` (km) – errata 2013, replaces Eq. 28        |

**3. Thermal radiation** (`calc_thermal_radiation`) – Eq. 32, 34, 36, 37 and 39. Fireball radius, thermal exposure with the Earth's curvature (the fireball sinks below the horizon at long range) and the ignition thresholds from Table 1. Only for impact speeds of at least 15 km/s. The radius at which the exposure drops to each threshold is found by bisection.

### Verification

Crater diameters for the scenarios in Table 6 of the article (45°, 20 km/s):

| Scenario                                       | Article  | This program |
|------------------------------------------------|----------|--------------|
| 40 m iron, 2500 kg/m³ target                   | 1.2 km   | 1.20 km      |
| 1.75 km stony, 2750 kg/m³ target               | 23.7 km  | 23.75 km     |
| 18 km stony, 2750 kg/m³ target                 | 186 km   | 185.6 km     |

The article's airburst example (75 m, 2000 kg/m³, 17 km/s) gives a breakup altitude of $\approx$ 64 km and a burst at $\approx$ 4.7 km (article: $\approx$ 66 km and $\approx$ 5 km).

## Troubleshooting

**The map is grey or shows "Access blocked".** OpenStreetMap blocks requests that do not identify the application. `tkintermapview` before version 1.32 always sent the same generic User-Agent. Upgrade it, using the same interpreter that runs the app:

```bash
python -m pip install --upgrade "tkintermapview>=1.32"
```

**Address search finds nothing or fails.** Search uses OpenStreetMap's Nominatim service and needs an internet connection and the same up-to-date `tkintermapview`. Nominatim allows about one request per second.

**`ModuleNotFoundError: No module named 'tkinter'`.** Install the system package (`sudo apt install python3-tk` on Debian/Ubuntu) or use a Python build that includes Tk.

## Limitations

- This is a quick regional estimate; the authors of the model stress its simplifications. The crater diameter is that of a fresh crater, measured rim to rim.
- Not modelled: air blast, seismic shaking, ejecta, impacts into water and tsunamis.
- No thermal zones are computed for airbursts.
- The target is always sedimentary rock; a pancaked swarm that reaches the ground is treated as a single crater (no crater fields).
- Extreme inputs (very large, fast objects) are far outside the model's validity and can give circles larger than the map can sensibly show.
