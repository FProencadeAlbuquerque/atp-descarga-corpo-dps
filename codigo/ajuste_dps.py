"""Ajusta (k1, L1, C) do modelo IEEE as medicoes de baixa tensao e valida."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from atpio import run, pl4, meter
import spd_model as S

BASE = Path(__file__).resolve().parent.parent

# Gerador do artigo de 2023, Tabela II: C [F], L [H], R [ohm]
GEN = {'8/20': (27e-6, 2.7e-6, .36), '10/350': (269e-6, 11.5e-6, 1.9), '1/130': (36e-6, 2.5e-6, 5.)}

WAVES = {  # nome: (pico A, forma, tmax, dt, VM medido, VR medido, E medida)
    '20k_8_20':  (20e3, '8/20', 33e-6, 2e-9, 1090, 1006, 353),
    '2k_10_350': (2e3, '10/350', 4e-3, 2e-8, 753, 742, 744),
    '7k_1_130':  (7e3, '1/130', 5e-4, 5e-9, 1700, 770, 800)}

def source(w):
    """Corrente do gerador RLC normalizada para o pico do ensaio."""
    pk, sh = WAVES[w][:2]
    C, L, R = GEN[sh]
    a, d = R / 2 / L, (R / 2 / L) ** 2 - 1 / L / C
    if d < 0:                                    # subamortecido: meia onda de seno
        o = np.sqrt(-d); tp = np.arctan(o / a) / o
        return 'rlc', a, o, pk / np.exp(-a * tp) / np.sin(o * tp), tp, np.pi / o
    s1, s2 = a - np.sqrt(d), a + np.sqrt(d)      # superamortecido: dupla exponencial
    tp = np.log(s2 / s1) / (s2 - s1)
    return 'dexp', s1, s2, pk / (np.exp(-s1 * tp) - np.exp(-s2 * tp)), tp, None


def deck(w, par, kind):
    s = source(w); tm = WAVES[w][2]; dt = WAVES[w][3]
    L = ['BEGIN NEW DATA CASE', f"{dt:8.1E}{tm:8.1E}", f"{100000:8d}{max(1, round(tm/dt/20000)):8d}       1       1       1       0       0       1       0"]
    src = []
    if s[0] == 'rlc':
        L[1:1] = []
        L += ['TACS HYBRID',
              f"98DECAY   =EXP(-{s[1]:.6E}*TIMEX)*SIN({s[2]:.6E}*TIMEX)*{s[3]:.6E}",
              f"98ISPD    =DECAY*(TIMEX.LT.{s[5]:.6E})",
              'BLANK TACS']
        src = ['60ISPD  -1' + ' '*50 + f"{'-1.':>10}{'1000.':>10}"]
    else:
        src = [f"15{'ISPD':<6}-1{s[3]:10.3E}{-s[1]:10.3E}{-s[2]:10.3E}{'':20}{'0.':>10}{'1000.':>10}"]
    L += S.cards('NSPD', 'S1', par, kind)
    L += ['BLANK BRANCH', meter('ISPD', 'NSPD'), 'BLANK SWITCH'] + src + ['BLANK SOURCE', '  NSPD', 'BLANK OUTPUT', 'BLANK PLOT', 'BEGIN NEW DATA CASE', 'BLANK']
    return '\n'.join(L) + '\n'

def sim(w, par, kind, tag=''):
    n = f'dps_{w}{tag}'
    d = run(n, deck(w, par, kind)); f = list(d.glob('*.pl4'))
    if not f or f[0].stat().st_size < 1000: raise RuntimeError((d/f'{n}.lis').read_text('latin1')[-2500:] if (d/f'{n}.lis').exists() else 'sem lis')
    t, nm, y = pl4(f[0])
    v = y[:, [k for k, x in enumerate(nm) if x[0] == '4'][0]]; i = y[:, [k for k, x in enumerate(nm) if x[0] in '89'][0]]
    return t, v, i

def metrics(t, v, i):
    k = np.abs(i).argmax()
    return dict(VM=float(v.max()), VR=float(v[k]), E=float(np.trapezoid(v*i, t)), Ipk=float(i[k]))


def all_metrics(par, kind, tag):
    with ThreadPoolExecutor(3) as ex:
        r = list(ex.map(lambda w: metrics(*sim(w, par, kind, tag)), WAVES))
    return dict(zip(WAVES, r))


def residual(m):
    return [m[w][k] / WAVES[w][n] - 1 for w in WAVES for n, k in ((4, 'VM'), (5, 'VR'))]


if __name__ == '__main__':
    f = S.formulas()
    raw = dict(L0=f['L0'], R0=f['R0'], L1=f['L1'], R1=f['R1'], C=f['C'] * 1e-3, LD=.045, k1=1., dt=2e-9)
    par0 = dict(raw, C=4.5)                     # C medida: 4,5 nF (Tabela III)
    mk = lambda x: dict(par0, k1=float(x[0]), L1=float(f['L1'] * np.exp(x[1] - 1)))
    sol = least_squares(lambda x: residual(all_metrics(mk(x), 'fitted', '_f')), [1., 1.],
                        diff_step=.02, bounds=([.7, -3], [1.3, 5]), max_nfev=20)
    best = mk(sol.x)
    res = {'medido': {w: dict(VM=v[4], VR=v[5], E=v[6]) for w, v in WAVES.items()},
           'curva AT escalada': all_metrics(raw, 'scaled', '_s'),
           'ajustado BT': all_metrics(best, 'fitted', '_f')}
    json.dump(dict(par=best, V10=S.V10, res=res), open(BASE / 'resultados' / 'dps_ajuste.json', 'w'), indent=1)
    print({k: round(v, 5) for k, v in best.items()})
    for n, r in res.items():
        for w, m in r.items():
            e = {k: f"{100*(m[k]/res['medido'][w][k]-1):+.1f}%" for k in ('VM', 'VR', 'E')}
            print(f"{n:20}{w:11}", {k: round(m[k]) for k in ('VM', 'VR', 'E')}, e)
