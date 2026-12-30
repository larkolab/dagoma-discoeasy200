"""Calibration assistant for the Dagoma DiscoEasy200 (see README.md)."""
import glob, math, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PORT, BAUD = '/dev/ttyUSB0', 250000
PROFILE = os.path.expanduser('~/.var/app/com.prusa3d.PrusaSlicer/config/PrusaSlicer/printer/Dagoma DiscoEasy200.ini')
MM_PER_TURN = 0.73     # left/right difference corrected by one turn of the left Z screw (measured 2026-12-26)
PAPER = 0.10           # thickness of an 80 g/m2 sheet
FRONT = (100, 40)      # calibration spot: front centre of the bed
TEST_OFFSET = 1.50     # temporary Z offset during the paper test


class Stop(Exception):
    """Something is wrong: give up the current operation."""


def port_user():
    for fd in glob.glob('/proc/[0-9]*/fd/*'):
        try:
            if os.path.realpath(fd) == os.path.realpath(PORT):
                return fd.split('/')[2]
        except OSError:
            pass
    return None


class Printer:
    def __init__(self, port=None):
        if port is None:
            import serial
            if not os.path.exists(PORT):
                raise Stop(f"{PORT} not found: is the printer on and the USB cable plugged in?")
            if (pid := port_user()):
                raise Stop(f"the printer is already in use (process {pid}), probably by a running print.")
            port = serial.Serial(PORT, BAUD, timeout=0.2)   # opening the port resets the board
            end, b = time.time() + 12, b''
            while b'SD card' not in b and time.time() < end:
                b += port.read(port.in_waiting or 1)
            time.sleep(1)
            port.reset_input_buffer()
        self.port = port
        self.g('M105')

    def g(self, cmd, silence=60):
        """Send one command and return the full reply."""
        self.port.write(cmd.encode() + b'\n')
        reply, last = [], time.time()
        while time.time() - last < silence:
            l = self.port.readline().decode('ascii', 'replace').strip()
            if not l:
                continue
            last = time.time()
            reply.append(l)
            if l.startswith('Error') or 'halted' in l:
                raise Stop(f"the printer reports: {l}")
            if l.startswith('ok'):
                return '\n'.join(reply)
        raise Stop(f"no reply to {cmd}")

    def number(self, pattern, cmd):
        r = self.g(cmd)
        if not (m := re.search(pattern, r)):
            raise Stop(f"unexpected reply to {cmd}: {r}")
        return float(m[1])

    def temperature(self):
        return self.number(r'T:(-?[\d.]+)', 'M105')

    def offset(self):
        return self.number(r'M851 Z(-?[\d.]+)', 'M503')

    def sensor_open(self):
        return bool(re.search(r'z_min:\s*open', self.g('M119')))

    def move(self, x=None, y=None, z=None, f=3000):
        axes = ''.join(f' {a}{v:.2f}' for a, v in (('X', x), ('Y', y), ('Z', z)) if v is not None)
        self.g(f'G1{axes} F{f}')
        self.g('M400')

    def home(self):
        self.g('M84 S0')                      # keep the motors on during calibration
        self.g('G91'); self.g('G1 Z10 F180'); self.g('G90'); self.g('M400')
        self.g('G28 X Y')
        self.move(100, 100)                   # the sensor must be above the bed
        self.check_sensor()
        if 'out. bed' in self.g('G28 Z'):
            raise Stop("Z homing refused (sensor outside the bed)")
        self.move(z=6, f=180)

    def check_sensor(self):
        if not self.sensor_open():
            raise Stop("Z sensor already triggered before going down: check the sensor and the bed.")

    def probe(self, x, y):
        self.move(z=6, f=180); self.move(x, y)
        self.check_sensor()
        return self.number(r'Bed.*?Z:\s*(-?[\d.]+)', 'G30')

    def slow_descent(self, x, y):
        """Displayed height when the sensor trips, including any G29 compensation."""
        self.move(z=6, f=180); self.move(x, y)
        self.check_sensor()
        for n in range(65, -1, -1):
            self.move(z=n * 0.02, f=60)
            if not self.sensor_open():
                return round(n * 0.02, 2)
        raise Stop("the sensor did not trip.")


def ask(text):
    return input(text).strip().lower().replace(',', '.')

def yes(text):
    return ask(text + ' [y/N] ') in ('y', 'yes')

def ready(p, hot=False):
    print("\nBed clear, nothing under the nozzle, one hand near the power switch.")
    if not yes("Ready?"):
        return False
    if not hot:
        cool_down(p)
    return True

def cool_down(p, target=50):
    p.g('M104 S0')
    if p.temperature() <= target:
        return
    print(f"Cooling below {target} C...")
    p.g('M106 S255')
    start = time.time()
    while (t := p.temperature()) > target:
        if time.time() - start > 600:
            p.g('M107')
            raise Stop("cooling takes too long.")
        print(f"  {t:.0f} C  ", end='\r', flush=True)
        time.sleep(5)
    p.g('M107'); print()

def read_slicer_offset():
    try:
        m = re.search(r'^z_offset = (-?[\d.]+)', open(PROFILE).read(), re.M)
        return float(m[1]) if m else 0.0
    except OSError:
        return None


def status(p):
    print(f"\nNozzle temperature: {p.temperature():.0f} C")
    print(f"Stored Z offset (M851): {p.offset():.2f}")
    d = read_slicer_offset()
    print("PrusaSlicer Z offset:", 'profile not found' if d is None else f'{d:.2f}')
    print(p.g('M119').replace('\nok', ''))

def level_axis(p):
    print("\n== X axis levelling (left Z screw) ==")
    if not ready(p):
        return
    previous, turned = None, None
    while True:
        p.home()
        pts = {}
        for name, x, y in (('centre', 100, 100), ('front left', 20, 20), ('front right', 180, 20),
                           ('back right', 180, 160), ('back left', 20, 160)):
            pts[name] = p.probe(x, y)
            print(f"  {name:12s} {pts[name]:.2f} mm")
        p.move(100, 100, 20, 180)
        diff = (pts['front left'] + pts['back left'] - pts['front right'] - pts['back right']) / 2
        twist = (pts['front left'] - pts['front right'] - pts['back left'] + pts['back right']) / 4
        print(f"Average left/right difference: {diff:+.2f} mm   (twist at the corners: +/-{abs(twist):.2f} mm)")
        per_turn = MM_PER_TURN
        if previous is not None and turned:
            measured = (previous - diff) / turned
            print(f"Measured effect of the last adjustment: {measured:.2f} mm per turn")
            if 0.4 < measured < 1.2:
                per_turn = measured
            elif measured < 0:
                print("WARNING: the difference grew, the screw was probably turned the wrong way.")
        if abs(diff) <= 0.10:
            print("Good: the axis is parallel to the bed. Now redo the Z offset (option 3).")
            break
        turns = diff / per_turn
        direction = 'UP' if turns > 0 else 'DOWN'
        print(f"\nTurn ONLY the left Z screw by {abs(turns):.2f} turn ({abs(turns) * 360:.0f} degrees),")
        print(f"in the direction that moves the left side of the axis {direction}. Do not touch the right screw.")
        if not yes("Turn the motors off so you can turn the screw?"):
            break
        p.g('M84')
        if ask("Press Enter once turned and your hands are clear (q to stop): ") == 'q':
            break
        previous, turned = diff, turns
    p.g('M84')

def paper_test(p):
    print("\n== Z offset with a sheet of 80 g/m2 paper ==")
    print("The nozzle must be clean (option 5): a hardened drop spoils the measurement.")
    if not ready(p):
        return
    old = p.offset()
    saved = False
    try:
        p.g(f'M851 Z-{TEST_OFFSET:.2f}')      # temporary, so that the film sits above Z = 0
        p.home()
        trigger = p.probe(*FRONT)
        z = trigger + 0.30
        p.move(z=z, f=60)
        print("\nSlide the sheet under the nozzle. It should move freely.")
        print("  1 = down 0.10   2 = down 0.05   3 = down 0.02   r = up 0.10")
        print("  ok = clear friction, but the sheet still slides   q = cancel")
        while True:
            c = ask(f"[{z - trigger:+.2f} mm from the sensor trigger] > ")
            if c == 'q':
                print("Cancelled, nothing changed."); return
            if c == 'ok':
                break
            if c not in ('1', '2', '3', 'r'):
                continue
            step = {'1': 0.10, '2': 0.05, '3': 0.02, 'r': -0.10}[c]
            if c == '1' and z - step < trigger - 0.40:
                print("Getting close: step limited to 0.05 mm."); step = 0.05
            if z - step < trigger - TEST_OFFSET + 0.05 or z - step > trigger + 3:
                print("Safety limit reached."); continue
            z -= step
            p.move(z=z, f=60)
        new = -(trigger - (z - PAPER))
        print(f"\nMeasured Z offset: {new:.2f}   (current: {old:.2f})")
        if not -TEST_OFFSET < new < 0:
            print("Implausible value, nothing saved."); return
        if ask('Remove the sheet, then type "save" (anything else cancels): ') != 'save':
            print("Nothing changed."); return
        p.g(f'M851 Z{new:.2f}'); p.g('M500'); p.g('M501')
        stored = p.offset()
        saved = abs(stored - round(new, 2)) < 0.006
        if not saved:
            raise Stop(f"unexpected value read back: {stored}")
        print(f"Saved and read back: {stored:.2f}. Now run option 4 (PrusaSlicer offset).")
    finally:
        if not saved:
            p.g('M501')                       # reload the stored settings
        p.g('G91'); p.g('G1 Z10 F180'); p.g('G90'); p.g('M400')

def slicer_offset(p):
    print("\n== PrusaSlicer Z offset (height error left after G28 + G29) ==")
    if not ready(p):
        return
    h = -p.offset()
    p.home()
    film = p.probe(*FRONT) - h                # displayed height of the film before G29
    before = p.slow_descent(*FRONT)
    p.move(z=6, f=180)
    runs = []
    for i in range(3):                        # G29 varies by almost 0.1 mm from run to run
        print(f"Automatic levelling (G29), run {i + 1} of 3...")
        p.home()                              # start from a fresh Z reference, as a print does
        p.g('G29')
        runs.append(p.slow_descent(*FRONT))
        p.move(z=6, f=180)
    after = sum(runs) / len(runs)
    print("Trigger heights:", ', '.join(f'{r:.2f}' for r in runs))
    p.move(z=20, f=180)
    d = round(film + after - before, 2)
    current = read_slicer_offset()
    print(f"Measured offset: {d:+.2f} mm   (current profile: {current})")
    if not -0.19 <= d <= 0.30:
        print("Out of range: first redo the axis levelling (2) and the Z offset (3)."); return
    if current is None:
        print("PrusaSlicer profile not found: enter this value in Printers > General > Z offset."); return
    if abs(d - current) < 0.03:
        print("Negligible difference, profile left as it is."); return
    if yes("Update the PrusaSlicer profile (PrusaSlicer must be closed)?"):
        t = open(PROFILE).read()
        os.makedirs(f'{HERE}/backups', exist_ok=True)
        open(f'{HERE}/backups/profile-{time.strftime("%Y%m%d-%H%M%S")}.ini', 'w').write(t)
        t = re.sub(r'^z_offset = .*\n?', '', t, flags=re.M).rstrip('\n') + f'\nz_offset = {d:.2f}\n'
        open(PROFILE, 'w').write(t)
        print("Profile updated. Slice existing .gcode files again.")

def clean_nozzle(p):
    print("\n== Nozzle cleaning at 200 C ==   WARNING: burns instantly.")
    if not ready(p, hot=True):
        return
    try:
        p.home()
        p.move(100, 100, 50, 180)
        p.g('M104 S200')
        start = mark = time.time(); t0 = p.temperature()
        while (t := p.temperature()) < 197:
            print(f"  {t:.0f} C  ", end='\r', flush=True)
            if time.time() - mark > 30:
                if t < t0 + 3:
                    raise Stop("the temperature is not rising.")
                mark, t0 = time.time(), t
            if time.time() - start > 300:
                raise Stop("heating takes too long.")
            time.sleep(2)
        print("\nBrush the tip and the sides, keep the brush away from the wires.")
        print("The heater stays on until you answer: do not leave the printer alone.")
        input("Press Enter when clean: ")
    finally:
        p.g('M104 S0')
    print("Heater off. The nozzle stays very hot for several minutes.")

def square_gcode(offset):
    """30 mm square, one 0.2 mm layer, using G29 and the profile's Z offset."""
    H, W = 0.20, 0.45
    epm = H * W / (math.pi * (1.75 / 2) ** 2)
    z = H + offset
    out, pos = [], [0, 0]
    def travel(x, y):
        out.extend(['G1 E-2 F1800', f'G1 Z{z + 1:.3f} F180', f'G1 X{x:.2f} Y{y:.2f} F4800', f'G1 Z{z:.3f} F180', 'G1 E2 F1800'])
        pos[:] = [x, y]
    def line(x, y, k=1):
        out.append(f'G1 X{x:.2f} Y{y:.2f} E{math.dist(pos, (x, y)) * epm * k:.4f} F1200'); pos[:] = [x, y]
    def frame(d):
        travel(85 - d, 25 - d)
        for q in ((115 + d, 25 - d), (115 + d, 55 + d), (85 - d, 55 + d), (85 - d, 25 - d)):
            line(*q)
    out += ['G90', 'M107', 'G28 X Y', 'G1 X100 Y100 F3000', 'G28 Z', 'G29', 'G1 Z15 F180', 'G1 X70 Y20 F3000',
            'M109 S205', 'M83', 'G92 E0', 'G1 E5 F120']
    travel(70, 20); line(70, 60, 1.8)
    for d in (4, 4 - W, -W / 2, -1.5 * W):
        frame(d)
    a = 2 * W - 0.12
    n = round((30 - 2 * a) / W); pitch = (30 - 2 * a) / n
    y = 25 + a + pitch / 2
    travel(85 + a, y)
    for i in range(n):
        line(115 - a if i % 2 == 0 else 85 + a, y)
        if i < n - 1:
            y += pitch; line(pos[0], y)
    out += ['G1 E-3 F1800', 'M104 S0', 'G91', 'G1 Z20 F180', 'G90', 'G1 X20 Y180 F3000', 'M400', 'M84']
    return '\n'.join(out) + '\n'

def run_print(p, path):
    """Hand over to print_gcode.py (Ctrl+C stops the print and turns the heater off)."""
    p.port.close()
    cmd = [sys.executable, f'{HERE}/print_gcode.py', path]
    if os.path.exists('/usr/bin/systemd-inhibit'):
        cmd = ['systemd-inhibit', '--what=sleep:idle:handle-lid-switch', '--why=3D print'] + cmd
    proc = subprocess.Popen(cmd)
    while True:
        try:
            proc.wait(); break
        except KeyboardInterrupt:
            print("\nStopping...")
    return Printer()

def print_square(p):
    d = read_slicer_offset()
    if d is None or not -0.19 <= d <= 0.30:
        raise Stop("PrusaSlicer offset missing or out of range (option 4).")
    print("\n== One-layer test square, about 5 min ==   Ctrl+C to stop.")
    if not ready(p, hot=True):
        return p
    path = f'{HERE}/test-square.gcode'
    open(path, 'w').write(square_gcode(d))
    p = run_print(p, path)
    print("Flat, fused lines = good.  Round or separate lines = too high.  Ridges = too low.")
    print("To correct: option 3, or change the Z offset by 0.02 to 0.05 (more negative = lower, option 8).")
    return p

def print_file(p):
    path = os.path.expanduser(input("Path of the .gcode file: ").strip().strip("'\""))
    if not os.path.isfile(path):
        print("File not found."); return p
    return run_print(p, path) if ready(p, hot=True) else p

def manual_offset(p):
    old = p.offset()
    try:
        v = float(ask(f"Current Z offset {old:.2f}. New value (more negative = lower nozzle): "))
    except ValueError:
        print("Nothing changed."); return
    if not -1.5 < v < 0 or (abs(v - old) > 0.1 and not yes(f"Change of {v - old:+.2f} mm, are you sure?")):
        print("Nothing changed."); return
    p.g(f'M851 Z{v:.2f}'); p.g('M500'); p.g('M501')
    print(f"Saved and read back: {p.offset():.2f}")

def backup(p):
    os.makedirs(f'{HERE}/backups', exist_ok=True)
    path = f'{HERE}/backups/printer-{time.strftime("%Y%m%d-%H%M%S")}.txt'
    open(path, 'w').write(p.g('M503') + '\n')
    print("Printer settings copied to", path)

MENU = """
=== DiscoEasy200 calibration ===
 1  Status (temperature, Z offset, endstops)
 2  Level the X axis (left Z screw)
 3  Z offset with a sheet of paper
 4  Z offset of the PrusaSlicer profile
 5  Clean the hot nozzle
 6  Print the test square
 7  Print a .gcode file
 8  Enter a Z offset by hand
 9  Back up the printer settings
 0  Quit
Suggested order: 5, 2, 3, 4, 6."""

def main(p):
    actions = {'1': status, '2': level_axis, '3': paper_test, '4': slicer_offset, '5': clean_nozzle,
               '6': print_square, '7': print_file, '8': manual_offset, '9': backup}
    try:
        while True:
            print(MENU)
            c = ask('> ')
            if c == '0':
                break
            if c in actions:
                try:
                    p = actions[c](p) or p
                except Stop as e:
                    print("STOPPED:", e)
                    p.g('M104 S0')
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted.")
    finally:
        try:
            p.g('M104 S0'); p.g('M107'); p.g('M84')
            print("Heater and motors off.")
        except Exception as e:
            print("WARNING: could not confirm that the heater is off, switch the printer off.", e)

if __name__ == '__main__':
    try:
        main(Printer())
    except Stop as e:
        sys.exit(f"STOPPED: {e}")
