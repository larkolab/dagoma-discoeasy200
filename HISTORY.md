# Calibration history

Dated record of measurements and attempts, for diagnosis only. **Many values here are out of date**: the current ones are in `README.md`.

## The problem and its causes

The first layer was either crushed into the film or did not stick. Three causes:

1. **Wrong Z offset**: with -1.20, the nozzle went 0.6 mm too low.
2. **Tilted X axis**: 1.5 mm of difference between the left and right of the bed. No single Z offset could work everywhere.
3. **Film damaged in the centre** by earlier prints (still in place).

## What was done

### 1. Checks
X, Y and Z endstops work, heating works, Z sensor repeatable to 0.01 mm. Nozzle brushed at 200 °C.

### 2. X axis levelling
Sensor trigger height in mm (higher = bed closer to the nozzle):

| Point | Before | After 1 turn | After 1 turn + 400° more |
|---|---|---|---|
| Front left | 2.05 | 1.64 | 1.28 |
| Front right | 0.10 | 0.41 | 0.84 |
| Back right | 0.70 | 1.03 | 1.43 |
| Back left | 1.82 | 1.41 | 1.01 |
| Centre | 1.21 | 1.21 | 1.21 |
| **Average left/right difference** | **1.54** | **0.81** | **0.01** |

- Only the **left Z screw** was turned, in the direction that moves the left side **up**, with the motors off.
- **One turn corrects 0.73 mm** of difference.
- A **twist of about ±0.2 mm at the corners** remains. This screw cannot correct it.

### 3. Z offset
Measured with a sheet of paper at the front of the bed (X100 Y40), cold nozzle: sensor trips at 1.12, paper drags at 0.62. Allowing 0.10 mm for the paper, the nozzle is 0.60 mm above the film when the sensor trips.

One-layer test squares (205 °C, 20 mm/s):

| Z offset | Result |
|---|---|
| **-0.60** | sticks everywhere, comes off easily without marks, slight ridges in the middle |
| -0.55 | too high: the outline separates from the infill |

### 4. PrusaSlicer offset
The first cube failed: round strands that did not stick. The nozzle was 0.13 mm too high:
- about 0.09 mm: homing is done at the centre, which is slightly higher than the front;
- about 0.04 mm: automatic levelling (`G29`).

First correction: `z_offset = -0.13`. The second cube printed well (sides 19.75 and 20.50 mm, height about 20 mm).

`G29` varies between runs: the height it computed at the front was 0.44, 0.48 then 0.53 mm, and -0.13 came from the lowest one. The first layer of the first pair of feet had gaps and the tips lifted. Final value: **-0.17**, the average.

### 5. First real part: the two feet
Pointed parts warp on an unheated bed. What worked: 6 mm brim, first layer at 210 °C, fan off for 3 layers. These settings are in the presets `0.20mm DiscoEasy200 brim` and `PLA Dagoma anti-warp`.

### 6. Large plate (186 x 118 mm)

| Attempt | Setup | Result |
|---|---|---|
| 1 | bare film, 6 mm brim, 0.28 mm first layer, fan on after layer 3 | good first layer, then the back left corner lifted by several mm and the front right one started to; stopped after 1 h 40 |
| 2 | glue stick, corner discs, 6 mm brim, 0.3 mm first layer, fan off for the plate, twist compensation | finished in about 4 h, all four corners flat |

The two corners that lifted are the low corners of the bed twist. Calculated first layer thickness there (0.30 mm wanted):

| Corner | Without compensation | With compensation |
|---|---|---|
| Back left | 0.47 mm | 0.34 mm |
| Front right | 0.43 mm | 0.30 mm |
| Front left | 0.18 mm | 0.30 mm |
| Back right | 0.12 mm | 0.30 mm |

A good-looking first layer does not rule out warping: the corners lifted later. All the changes were made together, so the effect of each one alone is unknown.

### 7. Nozzle held at 90 °C after a print
`M109 R90` in the end G-code waits for 90 °C but also leaves the target at 90 °C, so the nozzle never cooled further. `M104 S0` was added after it in the PrusaSlicer profile and in the existing G-code files. Not yet confirmed on the printer: at the end of the next print, the target must read 0.

### 8. New BuildTak 2 film (2026-12-29)
The old film was replaced by a thin adhesive BuildTak 2 sheet (the white warning text is printed on it, it is not a protective layer). Full recalibration:

- **X axis**: left Z screw turned 0.22 turn, average left/right difference now +0.01 mm.
- **Twist**: +/-0.30 mm at the corners (was 0.215), centre 0.19 mm higher than the corner average (was 0.07). Cause unknown; the bed is seated and no bubble was found. `TWIST` in `twist_compensation.py` was updated to 0.30. First print with it on 2026-12-30: a 98 x 81 mm flat-backed part (0.3 mm first layer, 6 mm brim), good result.
- **Paper test**: the first two attempts gave -0.05 and +0.05 because of a hardened drop, about 0.5 mm long, under the nozzle. After hot cleaning and unloading the filament: -0.65.
- **Slicer offset**: -0.10 (three `G29` runs, 0.54 mm each time).

| Z offset | Test square |
|---|---|
| -0.65 | gaps between lines, front edge detached, came off too easily |
| -0.69 | edges fused, thin grooves left |
| **-0.72** | lines fused, film texture visible underneath, sticks better |

**G-code sliced before 2026-12-29 22:44 must be sliced again**: with the old -0.17 it would put the nozzle about 0.1 mm too low.

### 9. Small parts
Print them one at a time at X100 Y40 with the brim and anti-warp presets (mushroom, flame and sprout came out well). A plate of three at X62, X100 and X138 failed: the right-hand part came loose. Likely cause: the bed twist, calculated 0.10 mm low there.

### 10. Silk PLA (2026-12-31)
ELEGOO PLA Silk Blue Green Orange, label 200 to 220 °C. Part: 66 x 19 mm base, 42 mm high.

- **Extrusion test** (5 cm at 1 mm/s, then 5 cm at 2 mm/s, head raised): clicking at 205 °C, none at 215 °C. Ordinary black and red PLA passed at 205 °C.

| Try | Position | First layer | Brim | Adhesive | Result |
|---|---|---|---|---|---|
| 1 | X100 Y40 | 215 °C, 0.2 mm, 17 mm/s | 6 mm | none recorded | right end of the brim lifted |
| 2 | X100 Y40 | 215 °C, 0.3 mm, 12 mm/s | 10 mm | glue | came off during the brim |
| 3 | X100 Y111, twist compensation | 220 °C, 0.3 mm, 12 mm/s | 10 mm | 3DLAC stick, smoothed | brim held at first, left end lifted after about 40 minutes; finished in 132 min, slightly deformed |

Likely main cause of the first two failures: the bed twist, calculated about 0.2 mm low under the front right end of the brim. Not proven, since several settings changed together.
