# Dagoma DiscoEasy200: calibration tools and notes

Calibration assistant, USB print sender, PrusaSlicer profiles and calibration history for one DiscoEasy200 without a heated bed.

> **These values belong to one specific printer.** Do not copy the Z offset, slicer offset or twist value: a wrong Z offset can drive the nozzle into the bed. Measure your own with `./calibrate`, and stay next to the printer with a hand near the power switch.

Commands below are run from the folder of this repository.

## Key values

| Setting | Value | Where |
|---|---|---|
| **Z offset** | **-0.72** since 2026-12-29 (BuildTak 2 film; was -0.60 on the old film) | printer memory (`M851 Z-0.72`, then `M500`) |
| **Slicer Z offset** | **-0.10 mm** since 2026-12-29 (was -0.17) | PrusaSlicer profile, `z_offset` |
| X axis levelling | 0.01 mm left/right difference (was 1.54 mm) | left Z screw |
| PLA temperature | 205 °C | PrusaSlicer profile |
| First layer | 0.2 mm at 17 mm/s | PrusaSlicer profile |
| Large parts (old film) | glue stick, corner discs, fan off, twist compensation | see "Printing large parts" |

The two height values go together: if the Z offset changes, check the slicer offset again.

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
- **Twist**: +/-0.30 mm at the corners (was 0.215), centre 0.19 mm higher than the corner average (was 0.07). Cause unknown; the bed is seated and no bubble was found. `TWIST` in `twist_compensation.py` was updated to 0.30, not yet tried on a print.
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

## Printing large parts

1. Clean the film with isopropyl alcohol. Spread a thin layer of glue stick under the whole part and 2 to 3 cm around the corners. Even it out with a barely damp cloth if needed (no lumps), then let it dry.
2. In PrusaSlicer, use the presets `0.20mm DiscoEasy200 brim` and `PLA Dagoma anti-warp`, with a 0.3 mm first layer.
3. Add 0.3 mm thick discs, 26 mm in diameter, at the corners.
4. Keep the fan off for the flat part ("Disable fan for the first" N layers; 21 for the 4 mm plate).
5. Export the G-code, then compensate the bed twist:

       python3 twist_compensation.py input.gcode output.gcode

6. Send the output file with `calibrate`, option 7. Avoid draughts and check the low corners (back left, front right) during the first two hours.
7. Let the part cool for 15 to 20 minutes before removing it. Cut off the brim and discs.

The compensation is full up to 0.5 mm of height and fades out at 4 mm. Its twist value (`TWIST`, 0.30 mm) comes from section 8: measure again and update it if the bed is moved or adjusted. Never apply it twice to the same file.

## Still to do

- The bed (Y) belt is slacker than the X belt. Likely cause of the wrong cube dimensions and of the infill being shifted from the outline (gap on the right diagonal edges). Tighten it, then print and measure the cube again.
- Possible crack in the orange head cover, on the left near the red wires: check it.
- Lubricate the rods and Z screws: slight squeak heard on 2026-12-29.

## Calibrating again

    ./calibrate

| When | Menu options |
|---|---|
| New film or nozzle | 5 (clean), 3 (Z offset), 4 (slicer offset), 6 (square) |
| Printer moved or knocked, or one side sticks and the other does not | 5, 2 (axis levelling), 3, 4, 6 |
| First layer only slightly too high or too low | 8, in steps of 0.02 to 0.05 (more negative = lower) |

- Slice files again in PrusaSlicer after changing the slicer offset (option 4).
- The tool refuses to start while a USB print is running.
- Ctrl+C stops the operation and turns the heater off. If the nozzle hits something, **switch the printer off**.
- Used on the real printer on 2026-12-29 for axis levelling, the paper test, the slicer offset and the test squares (options 2, 3, 4 and 6). Option 7 is not confirmed on the real printer yet. Keep a hand near the power switch.

## Going back to the 2026-12-29 values

1. Run `calibrate`, option 8, enter `-0.72`.
2. Close PrusaSlicer, then restore the profiles:

       C=~/.var/app/com.prusa3d.PrusaSlicer/config/PrusaSlicer
       cd prusaslicer-profiles
       cp "Dagoma DiscoEasy200.ini" "$C/printer/"
       cp PLA*.ini "$C/filament/"
       cp 0.20mm*.ini "$C/print/"

## Technical data

- Connection: `/dev/ttyUSB0`, 250000 baud. Opening the port **resets the board**: never do it during a print.
- Firmware: Dagoma Marlin 1.1.0-RC6 (March 2020), no heated bed.
- Steps/mm: X80 Y80 Z2560 E98. PID: P32.48 I6.40 D41.25.
- The Z sensor is 21 mm behind the nozzle. `G28 Z` is refused with the head in the corner: go to X100 Y100 first.
- Build volume 205 x 205 x 205 mm, 0.4 mm nozzle, 1.75 mm filament, 3.5 mm retraction.

## Files

- `calibrate`: starts the assistant (`calibrate.py`)
- `print_gcode.py`: sends a `.gcode` file over USB while monitoring the temperature
- `twist_compensation.py`: makes the first layers of a G-code file follow the bed twist
- `prusaslicer-profiles/`: copy of the 2026-12-29 profiles
- `backups/`: copies made by the assistant. `printer-20261229-200302.txt` was read before the new film was calibrated, so it still shows `M851 Z-0.60`
- `AGENTS.md`, `CLAUDE.md`: notes for coding agents (`CLAUDE.md` only imports `AGENTS.md`)
