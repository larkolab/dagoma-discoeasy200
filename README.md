# Dagoma DiscoEasy200: calibration tools and notes

Calibration assistant, USB print sender, PrusaSlicer profiles and settings for one DiscoEasy200 without a heated bed.

> **These values belong to one specific printer.** Do not copy the Z offset, slicer offset or twist value: a wrong Z offset can drive the nozzle into the bed. Measure your own with `./calibrate`, and stay next to the printer with a hand near the power switch.

Commands below are run from the folder of this repository.

## Key values

| Setting | Value | Where |
|---|---|---|
| **Z offset** | **-0.72** since 2026-12-29 (BuildTak 2 film) | printer memory (`M851 Z-0.72`, then `M500`) |
| **Slicer Z offset** | **-0.10 mm** since 2026-12-29 | PrusaSlicer profile, `z_offset` |
| X axis levelling | 0.01 mm left/right difference | left Z screw |
| PLA temperature | 205 °C (silk PLA: 215 °C, see "Printing silk PLA") | PrusaSlicer profile |
| First layer | 0.2 mm at 17 mm/s | PrusaSlicer profile |
| Large parts (old film) | glue stick, corner discs, fan off, twist compensation | see "Printing large parts" |

The two height values go together: if the Z offset changes, check the slicer offset again.

## Lessons learned

- **X axis levelling**: one turn of the left Z screw corrects 0.73 mm of left/right difference. It cannot correct the bed twist (about +/-0.30 mm at the corners).
- **Reading a test square**: gaps between lines, a detached edge or a square that comes off too easily mean the nozzle is too high. Lines fused with the film texture visible underneath are right.
- **Paper test**: clean the nozzle hot first. A hardened drop under it gave results 0.6 to 0.7 mm off.
- **Slicer offset**: `G29` varies by almost 0.1 mm between runs, so average several.
- **Small parts**: print them one at a time at X100 Y40, with the brim and anti-warp presets. A plate of three spread along X failed on the right.
- **Wide parts**: keep them at the bed centre, with twist compensation. At X100 Y40 the twist puts the nozzle 0.15 to 0.2 mm too high 40 mm to the right of centre, and as much too low on the left.
- **Large parts**: a good first layer does not rule out warping. The low corners of the twist (back left, front right) can lift later.
- **G-code sliced before 2026-12-29 22:44 must be sliced again**: its old offset (-0.17) puts the nozzle about 0.1 mm too low.
- **Clicking extruder**: test it with the head raised by pushing out 5 cm at 1 mm/s, then 5 cm at 2 mm/s. If it clicks with one filament only, try a higher temperature within the range on its label.
- **End of print**: `M109 R90` leaves the target at 90 °C, so `M104 S0` must follow it.

Measurements and failed attempts behind these points are in `HISTORY.md`.

## Printing large parts

1. Clean the film with isopropyl alcohol. Spread a thin layer of glue stick under the whole part and 2 to 3 cm around the corners. Even it out with a barely damp cloth if needed (no lumps), then let it dry.
2. In PrusaSlicer, use the presets `0.20mm DiscoEasy200 brim` and `PLA Dagoma anti-warp`, with a 0.3 mm first layer.
3. Add 0.3 mm thick discs, 26 mm in diameter, at the corners.
4. Keep the fan off for the flat part ("Disable fan for the first" N layers; 21 for the 4 mm plate).
5. Export the G-code, then compensate the bed twist:

       python3 twist_compensation.py input.gcode output.gcode

6. Send the output file with `calibrate`, option 7. Avoid draughts and check the low corners (back left, front right) during the first two hours.
7. Let the part cool for 15 to 20 minutes before removing it. Cut off the brim and discs.

The compensation is full up to 0.5 mm of height and fades out at 4 mm. Its twist value (`TWIST`, 0.30 mm) was measured on 2026-12-29 and used successfully on a 98 x 81 mm part: measure again and update it if the bed is moved or adjusted. Never apply it twice to the same file.

## Printing silk PLA

Settings for ELEGOO PLA Silk Blue Green Orange (label: 200 to 220 °C), found on 2026-12-31. Status: extrusion and walls are good, but one end of the first complete part lifted after about 40 minutes and left it slightly deformed. Corner discs are needed for a part this wide (66 mm). Not tried yet: discs with the fan off for 20 layers, then at 60 %.

| Setting | Value | Why |
|---|---|---|
| First layer | 220 °C, 0.3 mm, 12 mm/s | sticks less well than ordinary PLA; 220 °C is the maximum on the label |
| Other layers | 215 °C | the extruder clicked at 205 °C, not at 215 °C |
| Volumetric speed limit | 4 mm³/s | 4.8 mm³/s passed the extrusion test |
| Fan | off for the first 6 layers | less pull on the edges |
| Brim | 10 mm | |
| Position | bed centre (X100 Y111), twist compensation applied | the brim lifted at the front of the bed |
| Adhesive | thin layer of 3DLAC stick | |

1. Clean the film, then spread the 3DLAC stick under the part and its brim. It goes on thick: smooth it with a barely damp lint-free cloth and let it dry.
2. Use the presets `0.20mm DiscoEasy200 brim` and `PLA ELEGOO Silk`. The filament preset holds the temperatures, fan and flow limit; set the first layer height and speed, the brim width and the position by hand.
3. Export the G-code and run `twist_compensation.py` on it once.
4. Watch the brim, especially both ends. If an end lifts, stop the print.

Several settings were changed at once, so which one made the brim hold is not known: keep them together.

## Still to do

- Update the status of the silk PLA settings after the try with corner discs.
- Confirm that the heater target reads 0 at the end of a print (`M104 S0` in the end G-code).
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
- `prusaslicer-profiles/`: copy of the 2026-12-29 profiles, plus `PLA ELEGOO Silk` (2026-12-31)
- `backups/`: copies made by the assistant. `printer-20261229-200302.txt` was read before the new film was calibrated, so it still shows `M851 Z-0.60`
- `HISTORY.md`: dated calibration measurements and print attempts
- `AGENTS.md`, `CLAUDE.md`: notes for coding agents (`CLAUDE.md` only imports `AGENTS.md`)
