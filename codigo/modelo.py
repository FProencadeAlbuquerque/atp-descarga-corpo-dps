"""Caso coerente: descarga na MT com disrupcao dos isoladores -> trafo -> BT (A, B, N)
-> casa (N = PE na entrada) -> fiacao A, B, PE -> pessoa com a mao na fase A da tomada."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from atpio import run, rlc, meter, pl4
from sistema import line, arrester_mv, SPD, jmarti
import spd_model as S

RHO = 100.                                          # solo [ohm.m]
haste = lambda L, a: RHO / (2*np.pi*L) * (np.log(4*L/a) - 1)     # Dwight/Sunde
h, r, s = 2.5, .89e-3, 4e-3                         # fiacao 2,5 mm2: altura, raio, espacamento [m]
ZS, ZM = 60*np.log(2*h/r), 60*np.log(2*h/s)
Z1, Z0 = ZS - ZM, ZS + 2*ZM

DEF = dict(
    ipk=30e3, vao=.05, n_vaos=3, vf_mt=125e3, r_poste=round(float(haste(2., .15)), 1),
    r_trafo=15., l_bt=.1, r_casa=10.,
    vf_qd=6e3, vf_tom=4e3,                          # suportabilidade: categorias IV e III (220/380 V)
    l_int=20., entrada=False, tomada=False, lead=.5, # condutores do DPS: 0,5 m -> 0,5 uH
    piso='terra',                                   # 'terra' (solo remoto) ou 'pe' (equipotencializado)
    r_pe=3*RHO, vf_pele=1e3, dt=1e-8, tmax=1e-3)


def gap(a, b, v):
    """Chave controlada por tensao: fecha em |v| > v, so tenta abrir apos 1 s."""
    return f"  {a:<6}{b:<6}{-1.:10.1f}{1.:10.1f}{0.:10.1f}{v:10.1f}"


def deck(**kw):
    assert not set(kw) - set(DEF), set(kw) - set(DEF)
    c = {**DEF, **kw}
    o = ['BEGIN NEW DATA CASE', 'C Descarga, rede, casa e corpo humano com DPS modelo IEEE (caso coerente)',
         'C ' + ', '.join(f'{k}={v}' for k, v in kw.items())[:76],
         f"{c['dt']:8.1E}{c['tmax']:8.1E}", f"{100000:8d}{1:8d}       1       1       1       0       0       1       0",
         'TACS HYBRID', '91CORAC ' + ' '*52 + f"{-1.:10.1f}{1e3:10.1f}",
         'C QABS = int |i| dt [C];  I2T = int i2 dt [A2.s]', '98IABS    =ABS(CORAC)', '98IQUA    =CORAC*CORAC']
    for q, x in (('QABS', 'IABS'), ('I2T', 'IQUA')):
        o += [f" 1{q:<6}  +{x:<6}", f"{1.:10.1f}", f"{0.:10.1f}{1.:10.1f}"]
    o += ['33QABS  I2T', 'BLANK TACS']
    sw = [meter('CORAC', 'QUADR'), meter('SURTO', 'P0C')]
    n = c['n_vaos']; no = [f'P{k}' for k in range(n)] + ['MT']
    o += ['C Rede MT: poste atingido P0, vaos ate o trafo e 1 km para o outro lado']
    o += line('mv', 1., 'P0', 'FIM')
    for a, b in zip(no, no[1:]): o += line('mv', c['vao'], a, b)
    o += ['$VINTAGE,1', rlc('P0C', '', r=1e3)] + [rlc(f'FIM{p}', '', r=450.) for p in 'ABC']
    for k in range(n):
        if c['vf_mt']:
            o += [rlc(f'POS{k}', '', r=c['r_poste'])]
            sw += [gap(f'P{k}{p}', f'POS{k}', c['vf_mt']) for p in 'ABC']
    o += ['$VINTAGE,0']
    for p in 'ABC': o += arrester_mv(f'MT{p}', p, 'BTN')
    o += ['C Trafo 45 kVA de alta frequencia; BTN = neutro, aterrado no poste', '$VINTAGE,1']
    for p in 'ABC': o += [rlc(f'MT{p}', f'BT{p}', r=80, l=.033, c=.4e-3), rlc(f'BT{p}', 'BTN', r=5.5, l=.017)]
    o += [rlc('BTN', '', r=c['r_trafo']), '$VINTAGE,0', 'C Rede BT: condutores A, B e neutro']
    o += [x.replace('BTC   QDC   ', 'BTN   PE    ') for x in line('lv', c['l_bt'], 'BT', 'QD')]
    o += ['C Casa: neutro e PE ligados na entrada e aterrados', '$VINTAGE,1', rlc('PE', '', r=c['r_casa'])]
    o += [rlc(f'QD{p}', 'PE', r=100, l=100) for p in 'AB'] + ['$VINTAGE,0']
    o += ['C Fiacao interna A, B, PE no mesmo eletroduto']
    for i, (a, b, z, v) in enumerate((('QDA', 'TOMA', Z0, '2.9E8'), ('QDB', 'TOMB', Z1, '2.0E8'), ('PE', 'PET', 0, '')), 1):
        o += [f"-{i}{a:<6}{b:<6}{'':12}" + (f"{.007:6.3f}{z:6.0f}".rstrip() + '' if 0 else f"{'.007':>6}{f'{z:.0f}.':>6}{v:>6}{c['l_int']:6.1f} 1" if z else '')]
    for node, vf, g in (('QD', c['vf_qd'], 'PE'), ('TOM', c['vf_tom'], 'PET')):
        if vf: sw += [gap(f'{node}{p}', g, vf) for p in 'AB']
    for on, node, g in ((c['entrada'], 'QD', 'PE'), (c['tomada'], 'TOM', 'PET')):
        for p in 'AB' if on else '':
            q = ('E' if node == 'QD' else 'T') + p
            o += [f'C DPS IEEE adaptado, fase {p}, no {g}'] + S.cards(f'D{q}', f'S{q}', SPD, gnd=g, lead=c['lead'])
            sw += [meter(f'{node}{p}', f'D{q}')]
    f = 'PE' if c['piso'] == 'pe' else ''
    o += ['C Corpo: mao - braco - torax - duas pernas - pes', '$VINTAGE,1']
    for a, b in (('TOMA', 'MAO'), ('PER1', 'PLA1'), ('PER2', 'PLA2')):
        o += [rlc(a, b, r=1e4), rlc(a, b, c=.25)]
        if c['vf_pele']: sw += [gap(a, b, c['vf_pele'])]
    o += [rlc('MAO', 'TRONCO', r=200), rlc('TRONCO', 'CORAC', r=300)]
    for k in '12': o += [rlc('QUADR', 'PER'+k, r=300), rlc('PLA'+k, f, r=c['r_pe'])]
    o += ['$VINTAGE,0', 'BLANK BRANCH'] + sw + ['BLANK SWITCH']
    o += [f"15{'SURTO':<6}-1{c['ipk']*32.37/30:10.1f}{-11208.2:10.1f}{-783386.4:10.1f}{'':20}{0.:10.1f}{1e3:10.1f}", 'BLANK SOURCE',
          '  TOMA  PET   QDA   PE    BTN   MTC   P0C', 'BLANK OUTPUT', 'BLANK PLOT', 'BEGIN NEW DATA CASE', 'BLANK']
    assert max(map(len, o)) <= 80
    return '\n'.join(o) + '\n'


def solve(name, **kw):
    d = run(name, deck(**kw)); f = d / f'{name}.pl4'; lis = (d / f'{name}.lis').read_text('latin1')
    if 'KILL =' in lis or not f.exists() or f.stat().st_size < 1000:
        k = max(lis.find('You lose'), 0); raise RuntimeError(name + lis[k:k+1500] + lis[-900:])
    t, nm, y = pl4(f)
    return t, {('i:' if ty in '89' and a != 'TACS' else '') + (b if a == 'TACS' else a): y[:, k] for k, (ty, a, b) in enumerate(nm)}


def metrics(t, c):
    i = c['i:CORAC']; m = lambda v: float(np.abs(v).max())
    q, w = float(np.trapezoid(np.abs(i), t)), float(np.trapezoid(i*i, t))
    assert abs(c['QABS'][-1]/q - 1) < 5e-3 and abs(c['I2T'][-1]/w - 1) < 5e-3, (c['QABS'][-1], q, c['I2T'][-1], w)
    return dict(Ipk=m(i), Q=q, I2t=w, Vtom=m(c['TOMA']-c['PET']), Vqd=m(c['QDA']-c['PE']), Vpe=m(c['PE']), Vtoque=m(c['TOMA']),
                Vmt=m(c['MTC']), Vp0=m(c['P0C']), Ispd={k[2:]: m(v) for k, v in c.items() if k[:2] == 'i:' and k[2:4] in ('QD', 'TO')})


def lote(casos, n=6):
    for k in (1., *{v.get('vao', DEF['vao']) for v in casos.values()}): jmarti('mv', k)
    for k in {v.get('l_bt', DEF['l_bt']) for v in casos.values()}: jmarti('lv', k)
    def f(a):
        try: return a[0], metrics(*solve('M_'+a[0], **a[1]))
        except Exception as e: return a[0], repr(e)[-1500:]
    with ThreadPoolExecutor(n) as ex: return dict(ex.map(f, casos.items()))


DPS = {'sem': {}, 'entrada': dict(entrada=True), 'tomada': dict(tomada=True), 'ambos': dict(entrada=True, tomada=True)}
CASOS = {f'{p}_{k}': {**v, 'piso': q} for p, q in (('S', 'terra'), ('E', 'pe')) for k, v in DPS.items()}
if __name__ == '__main__':
    print('r_poste', DEF['r_poste'], 'Z0 %.0f Z1 %.0f' % (Z0, Z1))
    extra = {'S_sem_nd': dict(vf_qd=0, vf_tom=0), 'E_sem_nd': dict(vf_qd=0, vf_tom=0, piso='pe'), 'S_sem_nomt': dict(vf_mt=0), 'E_ent_nomt': dict(vf_mt=0, piso='pe', entrada=True)}
    for k, m in lote({**CASOS, **extra}).items():
        print(k, m if isinstance(m, str) else {a: (float(f'{b:.4g}') if not isinstance(b, dict) else {x: round(y) for x, y in b.items()}) for a, b in m.items()})
