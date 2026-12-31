"""Descarga -> rede MT -> trafo 45 kVA (alta freq.) -> rede BT -> residencia -> corpo.

Topologia e valores: Fig. 10 de Souza et al. (2025). Carregador e acoplamento
mao-celular so entram na opcao coupling=True, usada para conferir com o artigo.
"""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
from atpio import run, rlc, r92, meter, pl4
import spd_model as S

BASE = Path(__file__).resolve().parent.parent
_f = BASE / 'resultados' / 'dps_ajuste.json'
SPD = json.loads(_f.read_text())['par'] if _f.exists() else None

DEF = dict(
    L_mv1=1.0, L_mv2=1.0, L_lv=0.1,      # km: descarga-trafo, descarga-fim, trafo-casa
    far='match',                         # fim de MV2: 'match' (rede longa) ou 'open'
    entrada=False, tomada=False,         # DPS na entrada (A,B,C) e/ou na tomada (A,B)
    terra='comum',                       # retorno do para-raios MT: 'comum' (mesma haste do neutro),
                                         # 'ideal' (0 ohm) ou 'no_gnd' (no GND flutuante)
    fase='C',                            # fase MT atingida
    coupling=False, r_casa=0.0,          # r_casa: aterramento do DPS (0 = terra ideal do artigo)
    equip=False,                         # True: piso ligado ao PE da casa (equipotencializado)
    lead=0.0,                            # indutancia dos condutores do DPS [uH]
    l_int=50.0, r_trafo=15.0, r_pe=15.0, # fiacao interna [m], neutro do trafo, terra do pe [ohm]
    ipk=30e3, dt=1e-8, tmax=1e-3, plot=1)

MV = dict(x=(-1.1, 0.0, 1.1), h=12.0, mid=10.5, r=.4, rin=.0, rdc=.85)    # poste de 14 m
LV = dict(x=(0.0, 0.0, 0.0), h=(7.2, 7.0, 6.8), mid=(6.9, 6.7, 6.5), r=.4, rin=.0, rdc=.85)


@lru_cache(None)
def jmarti(kind, km):
    """Cartoes JMarti (100 ohm.m) produzidos pela rotina LINE CONSTANTS do ATP."""
    g = MV if kind == 'mv' else LV
    t = lambda v, i: v[i] if isinstance(v, tuple) else v
    c = ['BEGIN NEW DATA CASE', 'JMARTI SETUP', '$ERASE',
         'BRANCH  IN_001OUT001IN_002OUT002IN_003OUT003', 'LINE CONSTANTS', 'METRIC']
    for i in range(3):
        c.append(f"{i+1:3d}{.5:5.1f}{g['rdc']:8.3f} 4{'':8}{2*g['r']:8.3f}{g['x'][i]:8.2f}{t(g['h'],i):8.2f}{t(g['mid'],i):8.2f}")
    c.append('BLANK CARD ENDING CONDUCTOR CARDS')
    for f, x in ((5000., '1           1-9'), (5000., '1           1-9'), (.1, '1   7 10    1-9')):
        c.append(f"{100.:8.1f}{f:10.1f}{'':26}{km:8.3f}     {x}")
    c += ['BLANK CARD ENDING FREQUENCY CARDS', 'BLANK CARD ENDING LINE CONSTANT',
          f"{'':15}1       0       0   3.E-8", f"{.3:16.1f}      30       0       1       0       0       0",
          f"{.3:16.1f}      30       0       1       0       0       0       0", '$PUNCH',
          'BLANK CARD ENDING JMARTI SETUP', 'BEGIN NEW DATA CASE', 'BLANK CARD']
    n = f'l{kind}{km:g}'.replace('.', '')
    d = run(n, '\n'.join(c) + '\n')
    p = [f for f in d.iterdir() if f.suffix.lower() == '.pch']
    if not p:
        raise RuntimeError((d / f'{n}.lis').read_text('latin1')[-3000:])
    L = p[0].read_text('latin1').splitlines()
    return [x.rstrip() for x in L if x[:1] != 'C' and x[:1] != '$' and x.strip()]


def line(kind, km, a, b):
    out = []
    for x in jmarti(kind, km):
        for i, p in enumerate('ABC', 1):
            x = x.replace(f'IN_00{i}', f'{a}{p}'.ljust(6)).replace(f'OUT00{i}', f'{b}{p}'.ljust(6))
        out.append(x)
    return ['$VINTAGE,0'] + out


def arrester_mv(node, p, g=''):
    """Para-raios MT do usuario (Sistema2.acp): modelo IEEE simplificado, V10 = 46,2 kV."""
    v0 = [37400, 45000, 48600, 51200, 55200, 59000]
    v1 = [28000, 36400, 40000, 42600, 46600, 50400]
    i = [2e-9, 100, 1e3, 3e3, 1e4, 2e4]
    return ['$VINTAGE,1', rlc(node, g, r=1e6), rlc(node, f'M{p}1', l=.00016), rlc(f'M{p}1', f'M{p}2', l=.00049),
            '$VINTAGE,0'] + r92(f'M{p}1', g, zip(i, v0)) + r92(f'M{p}2', g, zip(i, v1))


def body(n, r_pe, ref=''):
    """Corpo humano, Fig. 3/10 (IEC TR 60479-4). n = no da mao em contato."""
    k = lambda a, b, c: [rlc(a, b, r=1e4), rlc(a, b, c=c)]
    return ['C Corpo: mao -> tronco -> coracao (300 ohm) -> pernas -> terra', '$VINTAGE,1'] + \
        k(n, 'MAO1', .25) + [rlc('MAO1', 'TRONCO', r=200)] + \
        [rlc('TRONCO', 'CAB1', r=200)] + k('CAB1', 'CAB2', 10.) + \
        [rlc('TRONCO', 'BR2', r=200)] + k('BR2', 'MAO2', .25) + [rlc('MAO2', 'PE1', c=.088e-3)] + \
        [rlc('TRONCO', 'CORAC', r=300), rlc('QUADR', 'PER1', r=300)] + k('PER1', 'PE1', .25) + \
        [rlc('QUADR', 'PER2', r=300)] + k('PER2', 'PE2', .25) + [rlc('PE2', ref, r=r_pe), '$VINTAGE,0']


def deck(**kw):
    c = {**DEF, **kw}
    if set(c) - set(DEF):
        raise KeyError(set(c) - set(DEF))
    dt, tm = c['dt'], c['tmax']
    o = ['BEGIN NEW DATA CASE', 'C Descarga em rede de distribuicao, residencia e corpo humano',
         'C ' + ', '.join(f'{k}={v}' for k, v in kw.items())[:76],
         f"{dt:8.1E}{tm:8.1E}", f"{100000:8d}{c['plot']:8d}       1       1       1       0       0       1       0"]
    o += ['TACS HYBRID', '91CORAC ' + ' ' * 52 + f"{-1.:10.1f}{1e3:10.1f}",
          'C QCORPO=int i [C]; QABS=int |i| [C]; ECORAC=energia em 300 ohm [J]',
          '98IABS    =ABS(CORAC)', '98PCOR    =300.*CORAC*CORAC']
    for q, s in (('QCORPO', 'CORAC'), ('QABS', 'IABS'), ('ECORAC', 'PCOR')):
        o += [f" 1{q:<6}  +{s:<6}", f"{1.:10.1f}", f"{0.:10.1f}{1.:10.1f}"]
    o += ['33QCORPOQABS  ECORAC', 'BLANK TACS']
    # rede MT; descarga na fase C no no RAI
    o += ['C Rede MT'] + line('mv', c['L_mv1'], 'RAI', 'MT') + line('mv', c['L_mv2'], 'RAI', 'FIM')
    o += ['$VINTAGE,1', rlc('RAI' + c['fase'], '', r=1e3)]
    o += [rlc(f'FIM{p}', '', r=450. if c['far'] == 'match' else 1e7) for p in 'ABC'] + ['$VINTAGE,0']
    g_mt = {'comum': 'NEUTRO', 'ideal': '', 'no_gnd': 'GND'}[c['terra']]
    for p in 'ABC':
        o += arrester_mv(f'MT{p}', p, g_mt)
    o += ['C Trafo 45 kVA, modelo de alta frequencia', '$VINTAGE,1']
    for p in 'ABC':
        o += [rlc(f'MT{p}', f'BT{p}', r=80, l=.033, c=.4e-3), rlc(f'BT{p}', 'NEUTRO', r=5.5, l=.017)]
    o += [rlc('NEUTRO', 'GND' if c['terra'] == 'no_gnd' else '', r=c['r_trafo']), '$VINTAGE,0', 'C Rede BT'] + line('lv', c['L_lv'], 'BT', 'QD')
    o += ['C Fiacao interna: fases A e B, Zc = 500 ohm, v = 290 m/us']
    for p in 'AB':
        o += [f"-1QD{p}   TOM{p}  {'':12}{.007:6.3f}{'500.':>6}{'2.9E8':>6}{c['l_int']:6.1f} 1"]
    o += ['$VINTAGE,1', rlc('QDB', 'CARGA', r=100, l=100), rlc('QDC', 'CARGA', r=10, l=1)]
    gnd = 'PE' if c['r_casa'] else 'GND' if c['terra'] == 'no_gnd' else ''
    if c['r_casa']:
        o += [rlc('PE', '', r=c['r_casa'])]
    o += ['$VINTAGE,0']
    sw = []
    for on, node, ph in ((c['entrada'], 'QD', 'ABC'), (c['tomada'], 'TOM', 'AB')):
        for p in ph if on else '':
            q = ('E' if node == 'QD' else 'T') + p
            o += [f'C DPS IEEE adaptado, fase {p}, ' + ('entrada' if node == 'QD' else 'tomada')]
            o += S.cards(f'D{q}', f'S{q}', SPD, gnd=gnd, lead=c['lead'])
            sw += [meter(f'{node}{p}', f'D{q}')]
    hand = 'TOMA'
    if c['coupling']:
        hand = 'MAO0'
        o += ['$VINTAGE,1', rlc('TOMA', 'TOMB', r=1.1e6), rlc('TOMA', 'TOMB', c=1e-3), rlc('TOMA', 'MAO0', c=.08e-3), '$VINTAGE,0']
    o += body(hand, c['r_pe'], 'PE' if c['equip'] else '') + ['BLANK BRANCH', meter('CORAC', 'QUADR'), meter('SURTO', 'RAI' + c['fase'])] + sw + ['BLANK SWITCH']
    o += [f"15{'SURTO':<6}-1{c['ipk']*32.37/30:10.1f}{-11208.2:10.1f}{-783386.4:10.1f}{'':20}{0.:10.1f}{1e3:10.1f}", 'BLANK SOURCE']
    o += ['  TOMA  QDA   MTC   MAO1  BTA', 'BLANK OUTPUT', 'BLANK PLOT', 'BEGIN NEW DATA CASE', 'BLANK']
    big = [x for x in o if len(x) > 80]
    assert not big, big
    return '\n'.join(o) + '\n'


def solve(name, **kw):
    d = run(name, deck(**kw))
    lis = (d / f'{name}.lis').read_text('latin1')
    f = d / f'{name}.pl4'
    if 'KILL =' in lis or not f.exists():
        k = lis.find('You lose')
        raise RuntimeError(f'{name}: ' + lis[k:k + 2500])
    t, nm, y = pl4(f)
    col = {}
    for k, (ty, a, b) in enumerate(nm):
        col[('i:' if ty in '89' and a != 'TACS' else '') + (b if a == 'TACS' else a)] = y[:, k]
    return t, col


def metrics(t, c):
    i = c['i:CORAC']; dt = t[1] - t[0]
    spd = {k[2:]: v for k, v in c.items() if k[2:] in ('QDA', 'QDB', 'QDC', 'TOMA', 'TOMB') and k[:2] == 'i:'}
    return dict(Ipk=float(np.abs(i).max()), Q=float(np.trapezoid(i, t)), Qabs=float(np.trapezoid(np.abs(i), t)),
                E=float(300 * np.trapezoid(i * i, t)), Vtom=float(np.abs(c['TOMA']).max()),
                Vqd=float(np.abs(c['QDA']).max()), Vmt=float(np.abs(c['MTC']).max()),
                Qtacs=float(c['QCORPO'][-1]), Qatacs=float(c['QABS'][-1]), Etacs=float(c['ECORAC'][-1]),
                Ispd={k: float(np.abs(v).max()) for k, v in spd.items()})
