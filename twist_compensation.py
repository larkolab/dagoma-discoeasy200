"""Bend the first layers of a sliced G-code file to follow the bed twist that G29 cannot correct.

Usage: twist_compensation.py input.gcode output.gcode
The twist was measured on 2026-12-29 (see README.md): front left and back right corners high,
front right and back left corners low. The correction fades out over the first millimetres.
Z cannot go below 0, so the correction is cut off there.
"""
import math, re, sys

TWIST = 0.30             # mm at the probed corners
CX, CY, HX, HY = 100, 111, 80, 70   # centre and half distances between the probed points
FADE_START, FADE_END = 0.5, 4.0     # printed height: full correction below, none above
MAX_SEGMENT = 5.0        # mm


def bed(x, y):
    return TWIST * (x - CX) / HX * (y - CY) / HY


def fade(z):
    return min(1.0, max(0.0, (FADE_END - z) / (FADE_END - FADE_START)))


def convert(lines):
    active, x, y, z = False, None, None, None
    for line in lines:
        code = line.split(';')[0].strip()
        if line.startswith(';LAYER_CHANGE'):
            active = True
        words = dict(re.findall(r'([XYZEF])(-?[\d.]+)', code)) if re.match(r'G[01] ', code) else {}
        if code == 'G91':
            active = False
        nx, ny, nz = (float(words[a]) if a in words else v for a, v in (('X', x), ('Y', y), ('Z', z)))
        if not active or not words or None in (nx, ny, nz) or fade(nz) == 0 or not set('XYZ') & set(words):
            x, y, z = nx, ny, nz
            yield line
            continue
        x0, y0 = (nx, ny) if x is None else (x, y)
        n = max(1, math.ceil(math.dist((x0, y0), (nx, ny)) / MAX_SEGMENT)) if 'X' in words or 'Y' in words else 1
        for i in range(1, n + 1):
            px, py = x0 + (nx - x0) * i / n, y0 + (ny - y0) * i / n
            out = f'G1 X{px:.3f} Y{py:.3f} Z{max(0.0, nz + fade(nz) * bed(px, py)):.3f}'
            if 'E' in words:
                out += f' E{float(words["E"]) / n:.5f}'     # relative extrusion
            if 'F' in words and i == 1:
                out += f' F{words["F"]}'
            yield out + '\n'
        x, y, z = nx, ny, nz


if __name__ == '__main__':
    source = open(sys.argv[1]).readlines()
    if not any(l.startswith('; use_relative_e_distances = 1') for l in source):
        sys.exit('relative extrusion required')
    open(sys.argv[2], 'w').writelines(convert(source))
