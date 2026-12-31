"""Figuras em largura de coluna IEEE (3,5 pol) para artigo_ieee/."""
import csv, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import modelo as M, sistema
B = sistema.BASE; O = B/'artigo_ieee'/'figs'; O.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family': 'STIXGeneral', 'mathtext.fontset': 'stix', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
def salva(f, n): f.savefig(O/f'{n}.pdf'); f.savefig(O/f'{n}.png', dpi=250); plt.close(f)
ND = dict(vf_qd=0, vf_tom=0); C = {**M.CASOS, 'S_semND': ND, 'E_semND': dict(piso='pe', **ND)}
est = {'semND': ('Sem DPS', '0', '-'), 'entrada': ('DPS na entrada', '.35', '--'), 'ambos': ('Entrada e tomada', '.6', '-')}
D = {p+k: M.solve(f'G_{p}{k}', **C[f'{p}_{k}']) for p in 'SE' for k in est}
f, ax = plt.subplots(2, 1, figsize=(3.5, 3.9), layout='constrained', sharex=True)
for a, p, t in zip(ax, 'SE', ('(a) Terra remota', '(b) Piso equipotencializado')):
    for k, (l, c, s) in est.items(): x, y = D[p+k]; a.plot(x*1e6, y['i:CORAC'], color=c, ls=s, lw=1.4, label=l)
    a.set(ylabel='Corrente no tórax (A)', xlim=(0, 300)); a.set_title(t, fontsize=9); a.grid(axis='y', color='.9', lw=.6)
ax[1].set_xlabel('Tempo (µs)'); ax[0].legend(frameon=False); salva(f, 'fig_corrente')
f, a = plt.subplots(figsize=(3.5, 2.3), layout='constrained')
for k in ('entrada', 'ambos'):
    l, c, s = est[k]; x, y = D['E'+k]; v = (y['TOMA']-y['PET'])/1e3; j = np.abs(v).argmax(); print(k, 'pico', v[j], 'kV em', x[j]*1e6, 'us')
    a.plot(x*1e6, v, color='0' if k == 'entrada' else '.6', ls='-', lw=1.3, label=l)
a.set(xlabel='Tempo (µs)', ylabel='Tensão fase–PE (kV)', xlim=(0, 10)); a.grid(axis='y', color='.9', lw=.6); a.legend(frameon=False); salva(f, 'fig_tensao')
r = {x['caso']: float(x['I2t_A2s']) for x in csv.DictReader(open(B/'resultados'/'tabela_caso.csv', encoding='utf-8-sig'), delimiter=';')}
R = [1, 2, 5, 10, 20, 50]; f, a = plt.subplots(figsize=(3.5, 2.8), layout='constrained')
for k, l, c, s, m in (('S_semND', 'Remota, sem DPS', '0', '-', 'o'), ('S_ambos', 'Remota, DPS duplo', '.45', '--', 's'), ('E_semND', 'Equip., sem DPS', '0', '-', '^'), ('E_ambos', 'Equip., DPS duplo', '.45', '--', 'D')):
    a.loglog(R, [r[f'R{q}{k}'] for q in R], color=c, ls=s, marker=m, ms=4, lw=1.4, label=l)
a.axhline(.116**2, color='.3', ls=':', lw=1.2); a.text(50, .116**2*1.25, 'IEEE Std 80', fontsize=8, ha='right')
a.set(xlabel='Aterramento da casa (Ω)', ylabel='$\\int i^2\\,dt$ (A²s)', ylim=(5e-5, 3)); a.set_xticks(R, R); a.minorticks_off(); a.grid(axis='y', color='.9', lw=.6)
f.legend(*a.get_legend_handles_labels(), loc='outside upper center', ncol=2, frameon=False, fontsize=8, columnspacing=1, handlelength=2.4); salva(f, 'fig_aterramento')
# circuito do DPS
f, a = plt.subplots(figsize=(3.5, 1.75)); a.set(xlim=(0, 70), ylim=(0, 35)); a.axis('off'); f.subplots_adjust(0, 0, 1, 1)
L = lambda x, y: a.plot(x, y, color='0', lw=1)
def bob(x, y, w, s):
    t = np.linspace(0, 4*np.pi, 90); a.plot(x+w*t/(4*np.pi), y+1.7*np.abs(np.sin(t)), color='0', lw=1); a.text(x+w/2, y+2.4, s, ha='center', va='bottom')
def par(x, y, l, r):
    bob(x+1, y+3, 8, l); L([x, x+1], [y+3]*2); L([x+9, x+10], [y+3]*2); L([x, x], [y-3, y+3]); L([x+10]*2, [y-3, y+3])
    L([x, x+1.5], [y-3]*2); L([x+8.5, x+10], [y-3]*2); a.add_patch(plt.Rectangle((x+1.5, y-4.2), 7, 2.4, fc='1', ec='0', lw=1)); a.text(x+5, y-4.8, r, ha='center', va='top')
def nl(x, s):
    L([x, x], [24, 17]); L([x, x], [9, 3]); a.add_patch(plt.Rectangle((x-1.6, 9), 3.2, 8, fc='.88', ec='0', lw=1)); L([x-3, x+3], [9.5, 16.5]); a.text(x+3.6, 11.5, s, va='center')
L([2, 5], [24, 24]); a.plot(2, 24, 'o', color='0', ms=3); a.plot(2, 3, 'o', color='0', ms=3); bob(5, 24, 9, '$L_D$'); L([14, 18], [24, 24]); par(18, 24, '$L_0$', '$R_0$'); L([28, 46], [24, 24])
L([32, 32], [24, 14]); L([29.8, 34.2], [14, 14]); L([29.8, 34.2], [12.6, 12.6]); L([32, 32], [12.6, 3]); a.text(28.8, 13.3, '$C$', ha='right', va='center')
nl(41, '$A_0$'); par(46, 24, '$L_1$', '$R_1$'); L([56, 62], [24, 24]); nl(62, '$A_1$'); L([2, 62], [3, 3]); a.text(1, 26, 'Fase', fontsize=8); a.text(1, 4.5, 'PE', fontsize=8)
salva(f, 'fig_dps')
