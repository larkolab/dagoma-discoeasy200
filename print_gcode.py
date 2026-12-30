# Sends a G-code file to the DiscoEasy200 over USB. Usage: print_gcode.py file.gcode
import serial,sys,time,re,signal
signal.signal(signal.SIGTERM,lambda *a: sys.exit("stopped"))
lines=[l.split(';')[0].strip() for l in open(sys.argv[1])]; lines=[l for l in lines if l]
s=serial.Serial('/dev/ttyUSB0',250000,timeout=0.2)
def wait(t,key=b'ok'):
    """Wait for a reply; t = max silence in seconds."""
    last=time.time()
    while time.time()-last<t:
        l=s.readline()
        if not l: continue
        last=time.time()
        if l[:3] in (b'Bed',b'Eqn'): print(l.decode('ascii','replace').strip(),flush=True)
        if l.startswith(key): return l.decode('ascii','replace')
        if l.startswith((b'Error',b'!!',b'start')) or b'halted' in l or b'cold extrusion' in l or b'out. bed' in l:
            raise RuntimeError('printer said: '+l.decode('ascii','replace').strip())
    raise RuntimeError('no answer from the printer')
def send(c,t=60): s.write(c.encode()+b'\n'); return wait(t)
done=False; target=0; t0=time.time(); lastT=0; pct=-1
try:
    end=time.time()+12; b=b''
    while b'SD card ok' not in b and time.time()<end: b+=s.read(s.in_waiting or 1)
    time.sleep(1); s.reset_input_buffer()
    if 'ok' not in send('M105'): raise RuntimeError('bad answer')
    for i,l in enumerate(lines):
        send(l)
        m=re.match(r'M10[49] S(\d+)',l)
        if m: target=int(m[1]) if l.startswith('M109') else 0
        if time.time()-lastT>5:
            lastT=time.time(); T=float(re.search(r'T:(-?[\d.]+)',send('M105'))[1])
            if T>235 or T<5 or (target and T<target-20): raise RuntimeError(f'temperature problem: {T}')
            p=100*i//len(lines)
            if p//5!=pct//5: pct=p; print(f'{time.strftime("%T")} {p}% T={T}',flush=True)
    done=True
finally:
    if not done:
        for c in ('M104 S0','G91','G1 Z10 F180','G90','M107'):
            try: s.write(c.encode()+b'\n'); time.sleep(.3)
            except Exception: pass
        time.sleep(4)
    print('RESULT','finished' if done else 'ABORTED, heater off','%.0f min'%((time.time()-t0)/60),flush=True)
