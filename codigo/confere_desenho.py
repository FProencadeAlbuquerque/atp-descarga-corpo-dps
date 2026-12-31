"""Le os .acp gerados e lista nos, terminais soltos e elementos em cada no."""
import collections, glob, os, re, struct, sys, zipfile
sys.stdout.reconfigure(encoding='utf-8')
def le(f):
    z = zipfile.ZipFile(f); b = z.read(z.namelist()[0]); comps, fios = [], []
    for m in re.finditer(rb'.\x00\x02\x00.{11}.{8}.{6}(.)\x00\x00\x00([A-Z0-9_]{1,12}\.SUP)', b, re.S):
        nm = m.end(); L = struct.unpack_from('<I', b, nm)[0]; p = nm + 12 + L
        comps.append((m.group(2).decode()[:-4], *struct.unpack_from('<3i', b, p), b[nm+4:nm+4+L].decode('latin1')))
    for m in re.finditer(rb'\x1e\x00\x02\x00..\x00\x00\x00\x00', b, re.S):
        fios.append((struct.unpack_from('<4i', b, m.start()+27), b[m.start()+25]))
    return struct.unpack_from('<I', b, 6)[0], comps, fios
def term(t, x, y, a, _):
    if t == 'SPLITTER': r = [(-20, 0), (20, -10), (20, 0), (20, 10)]
    elif t in ('HEIDLER', 'PROBE_V'): r = [(-20, 0)] if t == 'HEIDLER' else [(0, 20)]
    else: r = [(-20, 0), (20, 0)]
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[a]
    if t == 'HEIDLER': r = [(20, 0)]
    return [(x + c*u + s*v, y - s*u + c*v) for u, v in r]
for f in sorted(glob.glob('../atpdraw/*0_*.acp')):
    n, C, W = le(f); par = {}
    def fd(a):
        par.setdefault(a, a)
        while par[a] != a: a = par[a]
        return a
    for (a, b, c, d), _ in W: par[fd((a, b))] = fd((c, d))
    nos = collections.defaultdict(list); pts = set()
    for q in C:
        for i, p in enumerate(term(*q)): nos[fd(p)].append(f'{q[0]}@{q[1]},{q[2]}#{i}'); pts.add(p)
    grau = collections.Counter(p for (a, b, c, d), _ in W for p in ((a, b), (c, d)))
    solta = [p for p, g in grau.items() if g == 1 and p not in pts]
    print(os.path.basename(f), 'objetos', n, '=', len(C)+len(W), '| nos', len(nos), '| pontas de fio soltas', solta)
    z = zipfile.ZipFile(f); b = z.read(z.namelist()[0])
    from desenha import P, MOD
    at = []
    for m in re.finditer(rb'.\x00\x02\x00.{11}.{8}.{6}(.)\x00\x00\x00([A-Z0-9_]{1,12}\.SUP)', b, re.S):
        t = m.group(2).decode()[:-4]; p0 = m.end() + 12 + struct.unpack_from('<I', b, m.end())[0]
        if min(P[t][1]) > 0: at += [f'{t}@%d,%d#{i}' % struct.unpack_from('<2i', b, p0) for i, o in enumerate(P[t][1]) if b[p0 + o + 39]]
    print('   aterrados:', at)
    um = [v[0] for v in nos.values() if len(v) == 1]; print('   terminais sozinhos:', um)
    if 'T10_ambos' in f:
        for v in nos.values(): print('     ', ' '.join(v))
