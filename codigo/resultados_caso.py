"""Decks, tabela, figuras e tabelas LaTeX do caso coerente (modelo.py)."""
import csv, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import modelo as M, sistema
from sensib import base, var
B = sistema.BASE; TX = B/'latex'
for _d in ('figs','tabelas'): (TX/_d).mkdir(parents=True, exist_ok=True)
ND = dict(vf_qd=0, vf_tom=0); PE = dict(piso='pe')
casos = {**M.CASOS, 'S_semND': ND, 'E_semND': {**PE, **ND}}
RT = [1., 2., 5., 10., 20., 50.]
cur = {'S_semND': ('Terra remota, sem DPS', '0', '-', 'o'), 'S_ambos': ('Terra remota, DPS duplo', '.45', '--', 's'),
       'E_semND': ('Equipotencial, sem DPS', '0', '-', '^'), 'E_ambos': ('Equipotencial, DPS duplo', '.45', '--', 'D')}
sen = ['i10', 'i100', 'trafo5', 'casa2', 'casa50', 'bt300', 'vaos6', 'vfmt250', 'int40', 'lead2', 'pe1k', 'semPele', 'dt/2', 'tmax3']
col = ['S_semND', 'S_ambos', 'E_semND', 'E_ambos']
job = {**casos, **{f'R{r:g}{k}': {**casos[k], 'r_casa': r} for r in RT for k in cur},
       **{f'V{n}{k}'.replace('/', ''): {**casos[k], **var[n]} for n in sen for k in col}}
R = M.lote(job, 8); bad = {k: v for k, v in R.items() if isinstance(v, str)}; assert not bad, bad

for f in (B/'atp').glob('[SE]_*.atp'): f.unlink()
for k, v in casos.items(): (B/'atp'/f'{k}.atp').write_text(M.deck(**v), 'ascii', newline='\r\n')
with open(B/'resultados'/'tabela_caso.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';'); w.writerow('caso I_pico_A Q_uC I2t_A2s V_tomada_PE_V V_quadro_PE_V V_PE_terra_V I_DPS_A'.split())
    for k in [*casos, *(x for x in job if x not in casos)]:
        m = R[k]; w.writerow([k, *(f'{x:.4g}' for x in (m['Ipk'], m['Q']*1e6, m['I2t'], m['Vtom'], m['Vqd'], m['Vpe'])), ' '.join(f'{a}={b:.0f}' for a, b in m['Ispd'].items())])

def n(x, d=3):                                       # numero para \num, d algarismos
    if x == 0: return '0'
    e = int(np.floor(np.log10(abs(x))))
    if e < -2: return f'\\num{{{x/10**e:.{d-1}f}e{e}}}'
    r = round(x, d-1-e); return f'\\num{{{r:.{max(d-1-e, 0)}f}}}'
def tab(nome, spec, cab, linhas):
    (TX/'tabelas'/nome).write_text('\n'.join([f'\\begin{{tabular}}{{{spec}}}', '\\toprule', *cab, '\\midrule', *linhas, '\\bottomrule', '\\end{tabular}'])+'\n', 'utf-8')
L = []
for p, t in (('S', 'Terra remota'), ('E', 'Equipotencializado')):
    for i, (k, nome) in enumerate((('semND', 'Sem DPS, sem disrupção'), ('sem', 'Sem DPS, com disrupção'), ('entrada', 'DPS na entrada'), ('tomada', 'DPS na tomada$^a$'), ('ambos', 'DPS na entrada e na tomada'))):
        m = R[f'{p}_{k}']; arco = p == 'E' and k in ('sem', 'tomada')
        L.append(f"{t if i == 0 else ''} & {nome} & " + ('---$^{b}$' if arco else n(m['Ipk'])) + ' & ' + ('---$^{b}$' if arco else n(m['Q']*1e6)) + ' & ' + ('---$^{b}$' if arco else n(m['I2t'], 2))
                 + f" & {n(m['Vtom']/1e3, 2)} & {n(m['Vqd']/1e3, 2)} \\\\")
    if p == 'S': L.append('\\midrule')
tab('principal.tex', 'llccccc', [r'Piso & Proteção & $I_\text{pico}$ (A) & $Q$ (\si{\micro\coulomb}) & $\int i^2\,dt$ (\si{\ampere\squared\second}) & $V_\text{tomada}$ (kV) & $V_\text{quadro}$ (kV) \\'], L)
nome = {'i10': 'Descarga de \\SI{10}{\\kilo\\ampere}', 'i100': 'Descarga de \\SI{100}{\\kilo\\ampere}', 'trafo5': 'Terra do trafo: \\SI{5}{\\ohm}', 'casa2': 'Terra da casa: \\SI{2}{\\ohm}',
        'casa50': 'Terra da casa: \\SI{50}{\\ohm}', 'bt300': 'Rede BT de \\SI{300}{\\metre}', 'vaos6': 'Descarga a \\SI{300}{\\metre} do trafo', 'vfmt250': 'Isolador MT de \\SI{250}{\\kilo\\volt}',
        'int40': 'Fiação interna de \\SI{40}{\\metre}', 'lead2': 'Condutores do DPS: \\SI{2}{\\micro\\henry}', 'pe1k': 'Pé--solo: \\SI{1}{\\kilo\\ohm}', 'semPele': 'Pele sem ruptura',
        'dt/2': 'Passo de \\SI{5}{\\nano\\second}', 'tmax3': 'Janela de \\SI{3}{\\milli\\second}'}
row = lambda t, ks: f'{t} & ' + ' & '.join(f"{n(R[k]['Q']*1e6)} & {n(R[k]['I2t'], 2)}" for k in ks) + ' \\\\'
S = [row('Caso-base', col), '\\midrule'] + [x for s in sen for x in (['\\midrule'] if s == 'dt/2' else []) + [row(nome[s], [f'V{s}{k}'.replace('/', '') for k in col])]]
tab('sensibilidade.tex', 'lcccccccc', [r' & \multicolumn{4}{c}{Terra remota} & \multicolumn{4}{c}{Equipotencializado} \\', r'\cmidrule(lr){2-5}\cmidrule(lr){6-9}',
    r' & \multicolumn{2}{c}{Sem DPS} & \multicolumn{2}{c}{DPS duplo} & \multicolumn{2}{c}{Sem DPS} & \multicolumn{2}{c}{DPS duplo} \\', 'Variação' + r' & $Q$ & $\int i^2\,dt$'*4 + r' \\'], S)
aj = json.load(open(B/'resultados'/'dps_ajuste.json'))['res']; o = {'20k_8_20': '\\SI{20}{\\kilo\\ampere}, 8/20', '2k_10_350': '\\SI{2}{\\kilo\\ampere}, 10/350', '7k_1_130': '\\SI{7}{\\kilo\\ampere}, 1/130'}
T = [f"{o[w]}~\\si{{\\micro\\second}} & " + ' & '.join(f"\\num{{{aj['medido'][w][q]:.0f}}} & \\num{{{100*(aj['ajustado BT'][w][q]/aj['medido'][w][q]-1):+.1f}}} & \\num{{{100*(aj['curva AT escalada'][w][q]/aj['medido'][w][q]-1):+.1f}}}" for q in ('VM', 'VR', 'E')) + ' \\\\' for w in o]
tab('ajuste.tex', 'lccccccccc', [r' & \multicolumn{3}{c}{Tensão máxima (V)} & \multicolumn{3}{c}{Tensão residual (V)} & \multicolumn{3}{c}{Energia (J)} \\', r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}',
    'Impulso' + r' & Medida & BT (\%) & AT (\%)'*3 + r' \\'], T)

plt.rcParams.update({'font.family': 'serif', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.formatter.use_locale': False})
def salva(f, nm):
    f.savefig(TX/'figs'/f'{nm}.pdf'); f.savefig(B/'resultados'/f'{nm}.png', dpi=200)
fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.9), layout='constrained')
for a, p, tit in ((ax[0], 'S', '(a) Piso em terra remota'), (ax[1], 'E', '(b) Piso equipotencializado')):
    for k, lb, c, ls in (('semND', 'Sem DPS', '0', '-'), ('entrada', 'DPS na entrada', '.35', '--'), ('ambos', 'Entrada e tomada', '.6', '-')):
        t, y = M.solve(f'F_{p}{k}', **casos[f'{p}_{k}']); a.plot(t*1e6, y['i:CORAC'], color=c, ls=ls, lw=1.6, label=lb)
    a.set(title=tit, xlabel='Tempo (µs)', xlim=(0, 300)); a.title.set_fontsize(10); a.grid(axis='y', color='.9', lw=.6)
ax[0].set_ylabel('Corrente no tórax (A)'); ax[1].legend(frameon=False)
salva(fig, 'fig_corrente')
fig, a = plt.subplots(figsize=(5.4, 3.3), layout='constrained')
for k, (lb, c, ls, mk) in cur.items(): a.loglog(RT, [R[f'R{r:g}{k}']['I2t'] for r in RT], color=c, ls=ls, marker=mk, lw=1.6, ms=5, label=lb)
a.axhline(.116**2, color='.3', ls=':', lw=1.3); a.text(50, .116**2*1.2, 'IEEE Std 80 (50 kg)', fontsize=8, color='.2', ha='right')
a.set(xlabel='Aterramento da casa (Ω)', ylabel='∫i²dt (A²s)', ylim=(5e-5, 3)); a.set_xticks(RT, ['1', '2', '5', '10', '20', '50']); a.minorticks_off(); a.grid(axis='y', color='.9', lw=.6)
fig.legend(*a.get_legend_handles_labels(), loc='outside upper center', ncol=2, frameon=False, fontsize=9)
salva(fig, 'fig_aterramento')
# diagrama
fig, a = plt.subplots(figsize=(6.8, 3.0)); a.set(xlim=(0, 136), ylim=(4, 61)); a.axis('off'); fig.subplots_adjust(0, 0, 1, 1)
ln = lambda x, y, **k: a.plot(x, y, color=k.pop('color', '0'), lw=k.pop('lw', 1.3), **k)
def box(x, y, w, h, s, fc='1'): a.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec='0', lw=1.1, zorder=3)); a.text(x+w/2, y+h/2, s, ha='center', va='center', fontsize=8, zorder=4)
def terra(x, y):
    for i in range(3): ln([x-1.8+.6*i, x+1.8-.6*i], [y-.8*i]*2)
def dps(x, y0, y1, s): ln([x, x], [y0, y1]); box(x-3.2, (y0+y1)/2-3, 6.4, 6, s, '.85')
def res(x, y0, s): ln([x, x], [y0, y0-9]); box(x-3.6, y0-7.5, 7.2, 5, s); terra(x, y0-9)
ln([2, 44], [48, 48]); a.text(1, 50, '1 km', fontsize=8); a.text(24, 50, 'MT, 3 × 50 m', fontsize=8)
for x, s in ((12, 'P0'), (21, 'P1'), (30, 'P2')):
    ln([x, x], [48, 42]); a.annotate('', (x, 36.5), (x, 41.5), arrowprops=dict(arrowstyle='<->', lw=1)); ln([x, x], [36, 28]); box(x-4.2, 29.5, 8.4, 5, '23,7 Ω'); terra(x, 28); a.text(x+1, 44, s, fontsize=7.5)
a.annotate('30 kA', (12, 48.5), (12, 57), ha='center', fontsize=9, arrowprops=dict(arrowstyle='-|>', lw=1.8, color='0')); a.text(21, 20.5, 'disrupção: 125 kV', fontsize=7.5, ha='center')
dps(40, 48, 24, 'ZnO\nMT'); box(44, 41, 11, 13, 'Trafo\n45 kVA', '.93'); ln([49.5, 49.5], [41, 24]); ln([40, 49.5], [24, 24]); res(49.5, 24, '15 Ω')
ln([55, 128], [50, 50]); ln([55, 74], [46, 46]); ln([49.5, 128], [24, 24], ls='-'); a.text(58, 52, 'BT, 100 m', fontsize=8); a.text(58, 25.3, 'neutro', fontsize=8); a.text(56.3, 47, 'B', fontsize=7); a.text(56.3, 51, 'A', fontsize=7)
ln([74, 104], [46, 46]); ln([76, 76], [24, 24]); res(76, 24, '10 Ω'); a.text(76, 57, 'Entrada', ha='center', fontsize=9); a.text(104, 57, 'Tomada', ha='center', fontsize=9); a.text(90, 52, 'fiação, 20 m', ha='center', fontsize=8); a.text(90, 25.3, 'PE', ha='center', fontsize=8)
dps(76, 50, 24, 'DPS'); dps(104, 50, 24, 'DPS')
for x in (76, 104): ln([x], [50], marker='o', ms=3); ln([x], [24], marker='o', ms=3)
box(121, 33, 14, 12, 'Corpo\nZ pele + 650 Ω'.replace(' + ', '\n+ '), '.93'); ln([128, 128], [50, 45]); ln([128, 128], [33, 24], ls='--'); a.text(129, 27.5, 'piso\nequip.', fontsize=7.5, va='center')
ln([122.5, 122.5], [33, 15]); terra(122.5, 15); a.text(121.3, 18.5, 'terra remota', fontsize=7.5, ha='right')
salva(fig, 'fig_circuito')
print(open(TX/'tabelas'/'principal.tex', encoding='utf-8').read()); print(open(TX/'tabelas'/'sensibilidade.tex', encoding='utf-8').read()); print(open(TX/'tabelas'/'ajuste.tex', encoding='utf-8').read())
for k in casos: print(k, {a: b if isinstance(b, dict) else float(f'{b:.4g}') for a, b in R[k].items()})
