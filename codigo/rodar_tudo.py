"""Gera os .atp, roda os casos, grava tabela e figuras."""
import csv
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sistema as M
from lote import lote

DPS = {'sem': {}, 'entrada': dict(entrada=True), 'tomada': dict(tomada=True), 'ambos': dict(entrada=True, tomada=True)}
NOME = {'sem': 'Sem DPS', 'entrada': 'DPS na entrada', 'tomada': 'DPS na tomada', 'ambos': 'Entrada + tomada'}
casos = {f'T0_{k}': v for k, v in DPS.items()}
casos |= {f'T10_{k}': {**v, 'r_casa': 10.} for k, v in DPS.items() if k != 'sem'}
casos |= {f'EQ10_{k}': {**v, 'r_casa': 10., 'equip': True} for k, v in DPS.items() if k != 'sem'}
RT = [0., 1., 2., 5., 10., 15., 20.]
var = {f'R{r:g}': dict(entrada=True, r_casa=r) for r in RT}
val = {'ART_sem': dict(coupling=True, far='open', plot=1, tmax=2e-3), 'ART_dps': dict(coupling=True, far='open', plot=1, tmax=2e-3, entrada=True)}

R = lote({**casos, **var, **val})
bad = {k: v for k, v in R.items() if not isinstance(v, dict)}
assert not bad, bad
for k, v in casos.items():
    (M.BASE / 'atp' / f'{k}.atp').write_text(M.deck(**v), 'ascii', newline='\r\n')
ref = R['T0_sem']
with open(M.BASE / 'resultados' / 'tabela.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['caso', 'I_pico_coracao_A', 'Q_liquida_uC', 'Q_abs_uC', 'Q_abs_pct_do_sem_DPS', 'E_coracao_J', 'V_tomada_V', 'I_pico_DPS_A'])
    for k in [*casos, *var, *val]:
        m = R[k]
        row = [k, *(f'{x:.4g}' for x in (m['Ipk'], m['Q']*1e6, m['Qabs']*1e6, 100*m['Qabs']/ref['Qabs'], m['E'], m['Vtom'])),
               ' '.join(f'{a}={b:.0f}' for a, b in m['Ispd'].items())]
        w.writerow(row); print(*row, sep=' ; ')
        assert abs(m['Qabs']/m['Qatacs']-1) < 1e-3 and abs(m['E']/m['Etacs']-1) < 1e-3, k

plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
EST = {'sem': ('0', '-'), 'entrada': ('.25', '--'), 'tomada': ('.5', '-'), 'ambos': ('.5', ':')}
fig, ax = plt.subplots(figsize=(5.2, 3.2), layout='constrained')
for k in DPS:
    t, c = M.solve(f'T0_{k}', **casos[f'T0_{k}'])
    ax.semilogy(t[1:]*1e6, np.maximum(c['QABS'][1:]*1e6, 1e-3), color=EST[k][0], ls=EST[k][1], lw=1.8, label=NOME[k])
ax.set(xlabel='Tempo (µs)', ylabel='Carga no coração, ∫|i|dt (µC)', xlim=(0, 1000), ylim=(1, 1e5))
ax.grid(axis='y', color='.9', lw=.6); ax.legend(frameon=False, loc='center right', bbox_to_anchor=(1, .66))
fig.savefig(M.BASE / 'resultados' / 'fig_carga_tempo.png', dpi=300)
fig, ax = plt.subplots(figsize=(5.2, 3.0), layout='constrained')
ax.semilogy(RT, [R[f'R{r:g}']['Qabs']*1e6 for r in RT], 'o-', color='0', lw=1.8, ms=6, label='DPS na entrada')
ax.axhline(ref['Qabs']*1e6, color='.5', ls='--', lw=1.4, label='Sem DPS')
ax.set(xlabel='Resistência de aterramento da casa (Ω)', ylabel='Carga no coração, ∫|i|dt (µC)', ylim=(100, 1e5))
ax.grid(axis='y', color='.9', lw=.6); ax.legend(frameon=False, loc='lower right')
fig.savefig(M.BASE / 'resultados' / 'fig_carga_aterramento.png', dpi=300)
