# Dagoma DiscoEasy200: notes for coding agents

Current values, lessons and restore steps are in `README.md`. Read it first and update it when a value changes.
`HISTORY.md` holds past measurements: read it only to diagnose a drift or a failed print, never take a current value from it. Add dated measurements there, not in `README.md`.

## Language
Code, file names, program messages and docs in English. Talk to the user in French.

## Safety
- **Opening `/dev/ttyUSB0` resets the board and kills a running print.** Check first that nothing holds the port (`fuser /dev/ttyUSB0`), even for a read-only query.
- The user is the emergency stop. Before any motion or heating, ask them to confirm that the bed is clear and a hand is near the power switch. They must be next to the printer.
- Ctrl+C on `print_gcode.py` stops the print, turns the heater off and lifts the head. SIGTERM does the same. Never use SIGKILL: the heater would stay on.
- Check that `M119` reports `z_min: open` before any downward move. Brush the nozzle hot (200 C), do paper tests cold.
- Never save a new Z offset (`M500`) without showing it to the user first.

## Printer behaviour
- 250000 baud, Marlin 1.1.0-RC6 (Dagoma). Wait for `ok` after each command; long moves print `echo:busy`. Send `M400` before reading a position or an endstop.
- Position is lost on each port opening: raise Z by 10 mm (relative) and home again. Homing order: `G28 X Y`, move to X100 Y100, `G28 Z`. In the corner, `G28 Z` answers `Z probe out. bed` and does nothing.
- Idle motors switch off after a while. `M84 S0` keeps them on, `M84` releases them.
- Z cannot be commanded below 0. The Z sensor is contactless and sits 21 mm behind the nozzle (Y+21).
- `G30` probes at the current position. `G28 Z` always displays the stored offset, so use `G30` to compare heights.
- `G29` corrects the tilt but leaves a height error that varies by almost 0.1 mm between runs. Average several runs.

## Height model
- `M851` (printer memory) = minus the nozzle height above the film when the sensor trips.
- `z_offset` (PrusaSlicer printer profile) = correction of the error left at the front of the bed by `G28` + `G29`.
- G-code that skips `G29` must not reuse the slicer value: measure the local bed height instead.
- After changing `M851`, measure `z_offset` again (option 4 of `calibrate`).

## Known limits
- BuildTak 2 film since 2026-12-29: no acetone, no nozzle contact. Print small parts one at a time at X100 Y40, and wide ones at the bed centre with twist compensation. Silk PLA has its own settings: see "Printing silk PLA" in `README.md`.
- G-code sliced before 2026-12-29 22:44 (`z_offset = -0.17`) is out of date: slice it again before printing.
- The bed has a twist of about +/-0.3 mm at the corners that the left Z screw cannot fix. For large parts, run `twist_compensation.py` once on the sliced file.
- Large parts need glue stick, corner discs and the fan off: see "Printing large parts" in `README.md`.
- `M109 R90` leaves the target at 90 C: always follow it with `M104 S0` in end G-code.
- The start G-code draws a purge line at Y4 from X40 to X110: keep parts and brims behind Y10.
- Parts with pointed ends need the brim and anti-warp presets.
- Open mechanical issues are listed under "Still to do" in `README.md`.

## Working on the tools
- Active PrusaSlicer presets: `~/.var/app/com.prusa3d.PrusaSlicer/config/PrusaSlicer/{printer,filament,print}/`. `prusaslicer-profiles/` holds a dated copy; refresh it when a preset change is validated. Close PrusaSlicer before editing presets.
- Slice from the command line (PrusaSlicer is a user Flatpak and may not see `/tmp`, so keep files under the home folder):

      flatpak run com.prusa3d.PrusaSlicer --load PRINTER.ini --load FILAMENT.ini --load PRINT.ini --center 100,40 --export-gcode -o out.gcode part.stl

- `calibrate.py`: `Printer(port=...)` accepts a fake serial object with `write` and `readline`, so test changes without the hardware.
- Python environment: `.venv` (only `pyserial`), created by `./calibrate`.
