"""Monta e roda no ATP os casos com tensao induzida, sobre o mesmo circuito de modelo.py."""
from functools import lru_cache
import numpy as np, modelo as M, induzida as I
from atpio import run, pl4, rlc, WORK
from sistema import line, jmarti
TF, TG = np.arange(0, 2e-4 + I.DT/2, I.DT), np.arange(0, 1e-3 + 2e-7, 4e-7)   # passo fino ate 200 us e grosso ate 1 ms (janela da descarga direta)
T = np.r_[TF, TG[TG > TF[-1] + 1e-9]]


def fontes_t(*a, i, **k):
    (a1, b1), (a2, b2) = (I.fontes(*a, i(t), t, **k) for t in (TF, TG)); m = TG > TF[-1] + 1e-9
    return np.c_[a1, a2[:, m]], np.c_[b1, b2[:, m]]


HM, XM = [11.]*3, [-1.1, 0., 1.1]                      # alturas medias (as do LINE CONSTANTS)
HB, XB = [7.0, 6.8, 6.6], [0.]*3
DEF = dict(x0=150., y0=60., ipk=30e3, al=11208.2, be=783386.4, beta=.5, rho=100.)


@lru_cache(None)
def injecoes(l_bt=100., **k):
    """Corrente injetada em cada no: soma de Yc.F dos trechos que chegam nele. x=0 em P0, trafo em x=150 m."""
    c = {**DEF, **k}; import hashlib, inspect
    arq = WORK/('campo_'+hashlib.md5((inspect.getsource(I)+repr((len(T), l_bt, sorted(c.items())))).encode()).hexdigest()+'.npz')
    if arq.exists(): return dict(np.load(arq))
    i = lambda t: I.corrente(t, c['ipk'], c['al'], c['be']); J = {}
    tr = [(-1000., 0., 'FIM', 'P0', HM, XM), (0., 50., 'P0', 'P1', HM, XM), (50., 100., 'P1', 'P2', HM, XM), (100., 150., 'P2', 'MT', HM, XM), (150., 150.+l_bt, 'BT', 'QD', HB, XB)]
    for a, b, na, nb, h, x in tr:
        F = fontes_t(a, b, h, x, c['x0'], c['y0'], i=i, b=c['beta'], rho=c['rho']); Y = I.yc(h, x)
        for n, f in zip((na, nb), F):
            for p, j in zip('ABC', Y @ f):
                q = {'BTC': 'BTN', 'QDC': 'PE'}.get(n+p, n+p); J[q] = J.get(q, 0) + j
    np.savez(arq, **J); return J


def deck(ind, solo=False, **kw):
    """solo=True: soma a elevacao de potencial do solo, -rho.i/(2 pi r), em serie com os aterramentos."""
    c = {**M.DEF, 'tmax': 1e-3, **kw}; s = M.deck(**{'tmax': 1e-3, **kw}).split('\n'); g = {**DEF, **ind}
    s = [x for x in s if not x.startswith('15SURTO') and 'SURTO P0C' not in x and x != rlc('P0C', '', r=1e3)]
    J = dict(injecoes(l_bt=1e3*c['l_bt'], **ind))
    if solo:
        i = I.corrente(T, g['ipk'], g['al'], g['be']); v = lambda x: -M.RHO*i/(2*np.pi*np.hypot(x-g['x0'], g['y0'])); xc = 150+1e3*c['l_bt']
        for n, x, r in (('BTN', 150., c['r_trafo']), ('PE', xc, c['r_casa'])) + ((('PLA1', xc, c['r_pe']), ('PLA2', xc, c['r_pe'])) if c['piso'] == 'terra' else ()): J[n] = J.get(n, 0) + v(x)/r
    f = 1.
    while True:                                        # limite do ATP: 900 fontes
        src = [y for n, j in J.items() for y in I.cartoes(n, j, T, f*(.05 if n[:2] in ('BT', 'QD', 'PE', 'PL') else .2))]
        if len(src) < 880: break
        f *= 1.25
    k = s.index('BLANK SOURCE'); s[k:k] = src; s[1] = 'C Tensao induzida, rede, casa e corpo humano com DPS modelo IEEE'
    return '\n'.join(s), f


def solve(name, ind, **kw):
    txt, n = deck(ind, **kw); d = run(name, txt); lis = (d/f'{name}.lis').read_text('latin1'); f = d/f'{name}.pl4'
    if 'KILL =' in lis or not f.exists(): k = max(lis.find('You lose'), 0); raise RuntimeError(name+f' tol x{n} '+lis[k:k+1500])
    t, nm, y = pl4(f)
    return t, {('i:' if ty in '89' and a != 'TACS' else '') + (b if a == 'TACS' else a): y[:, q] for q, (ty, a, b) in enumerate(nm)}


def metrics(t, c): return M.metrics(t, {**c})


ND = dict(vf_qd=0, vf_tom=0)
CASOS = {**M.CASOS, 'S_semND': ND, 'E_semND': dict(piso='pe', **ND)}
VAR = {'base': ({}, {}), 'y100': (dict(y0=100.), {}), 'y200': (dict(y0=200.), {}), 'casa': (dict(x0=250.), {}), 'i100': (dict(ipk=100e3, y0=110.), {}),
       'subs': (dict(ipk=12e3, be=5e6), {}), 'beta3': (dict(beta=1/3), {}), 'solo': ({}, dict(solo=True)), 'casa2': ({}, dict(r_casa=2.)), 'casa50': ({}, dict(r_casa=50.)),
       'bt300': ({}, dict(l_bt=.3)), 'int40': ({}, dict(l_int=40.)), 'dt2': ({}, dict(dt=5e-9))}


def lote(jobs, n=8):
    """jobs: nome -> (ind, kw). Campo em processos, ATP em threads."""
    from concurrent.futures import ThreadPoolExecutor
    for k in (1., .05): jmarti('mv', k)
    for l in {kw.get('l_bt', .1) for _, kw in jobs.values()}: jmarti('lv', l)
    def um(a):
        try: return a[0], metrics(*solve('I_'+a[0].replace('|', '_'), a[1][0], **a[1][1]))
        except Exception as e: return a[0], repr(e)[:600]
    with ThreadPoolExecutor(n) as ex: return dict(ex.map(um, jobs.items()))


if __name__ == '__main__':
    # validacao no ATP: so a linha MT (JMarti), pontas em 450 ohm, sem isoladores nem trafo
    J = injecoes(x0=0.); i = I.corrente(TF); t0 = 6e-6
    F1 = I.fontes(-1000, 0, HM, XM, 0., 60., i, TF); F2 = I.fontes(0, 1000, HM, XM, 0., 60., i, TF); Y = I.yc(HM, XM)
    o = ['BEGIN NEW DATA CASE', '  1.0E-8  1.0E-5', f"{100000:8d}{1:8d}       1       1       1       0       0       1       0"]
    o += line('mv', 1., 'FA', 'P0') + line('mv', 1., 'P0', 'FB') + ['$VINTAGE,1'] + [rlc(f'F{e}{p}', '', r=450.) for e in 'AB' for p in 'ABC'] + ['$VINTAGE,0', 'BLANK BRANCH', 'BLANK SWITCH']
    for n, f in (('FA', F1[0]), ('P0', F1[1]+F2[0]), ('FB', F2[1])):
        for p, j in zip('ABC', Y @ f): o += I.cartoes(n+p, j, TF, .2)
    o += ['BLANK SOURCE', '  P0A   P0B   P0C', 'BLANK OUTPUT', 'BLANK PLOT', 'BEGIN NEW DATA CASE', 'BLANK']
    d = run('valind', '\n'.join(o)+'\n'); t, nm, y = pl4(d/'valind.pl4')
    v = ((F1[1]+F2[0])/2)
    for k, (_, a, _) in enumerate(nm):
        p = v['ABC'.index(a[-1])]; r = np.interp(t, TF, p); g = t < t0
        print(a, f'ATP {y[g, k].max()/1e3:.1f} kV  Python {r[g].max()/1e3:.1f} kV  NRMSE {100*np.sqrt(np.mean((y[g,k]-r[g])**2))/np.ptp(r[g]):.2f}%')
    ideal = I.fontes(-1000, 0, HM, XM, 0., 60., i, TF, rho=0)[1][1].max()/1e3; print(f'solo ideal {ideal:.1f} kV; 100 ohm.m {F1[1][1].max()/1e3:.1f} kV')
    print('fontes no caso', deck({})[1])
    t, c = solve('IT_sem', {}, vf_qd=0, vf_tom=0); print({k: f'{np.abs(q).max():.4g}' for k, q in c.items()})
