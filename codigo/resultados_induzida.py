"""Casos com tensao induzida: decks, CSV, tabelas e figura do artigo (rodar campo_pre.py antes acelera)."""
import csv, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import induzida_atp as A, sistema
B = sistema.BASE; O = B/'artigo_ieee'
for _d in ('figs', 'tabelas'): (O/_d).mkdir(parents=True, exist_ok=True)
J = {f'{v}|{c}': (i, {**k, **A.CASOS[c]}) for v, (i, k) in A.VAR.items() for c in A.CASOS}
R = A.lote(J); bad = {k: v for k, v in R.items() if isinstance(v, str)}; assert not bad, list(bad.items())[:2]
(B/'atp'/'induzida').mkdir(exist_ok=True)
tol = {}
for k, (i, kw) in J.items():
    v, c = k.split('|')
    if v in ('base', 'solo'):
        txt, tol[k] = A.deck(i, **kw); (B/'atp'/'induzida'/f"I{'R' if v == 'solo' else ''}{c}.atp").write_text(txt, 'ascii', newline='\r\n')
print('tolerancia relaxada', {k: v for k, v in tol.items() if v > 1})
with open(B/'resultados'/'tabela_induzida.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';'); w.writerow('variacao caso I_pico_A Q_uC I2t_A2s V_tomada_PE_V V_quadro_PE_V V_PE_terra_V V_MT_trafo_V V_P0_V I_DPS_A'.split())
    for k, m in R.items(): w.writerow([*k.split('|'), *(f'{x:.4g}' for x in (m['Ipk'], m['Q']*1e6, m['I2t'], m['Vtom'], m['Vqd'], m['Vpe'], m['Vmt'], m['Vp0'])), ' '.join(f'{a}={b:.0f}' for a, b in m['Ispd'].items())])
json.dump(R, open(B/'resultados'/'induzida.json', 'w'))
for v in A.VAR:
    print(f"{v:7} P0 {R[v+'|S_semND']['Vp0']/1e3:5.0f} MT {R[v+'|S_semND']['Vmt']/1e3:4.0f} |", ' | '.join(f"{c[:8]} {R[v+'|'+c]['Ipk']:5.2f}A {R[v+'|'+c]['Q']*1e6:5.1f}uC {R[v+'|'+c]['I2t']:.1e} t{R[v+'|'+c]['Vtom']/1e3:4.1f} q{R[v+'|'+c]['Vqd']/1e3:4.1f}" for c in ('S_semND', 'S_ambos', 'E_semND', 'E_ambos', 'E_entrada', 'E_tomada')))
# ---- figura e tabelas do artigo ----
plt.rcParams.update({'font.family': 'STIXGeneral', 'mathtext.fontset': 'stix', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
f, ax = plt.subplots(2, 1, figsize=(3.5, 3.9), layout='constrained', sharex=True)
for c, l, cor, ls in (('semND', 'Sem DPS', '0', '-'), ('entrada', 'DPS na entrada', '.35', '--'), ('ambos', 'Entrada e tomada', '.6', '-')):
    t, y = A.solve(f'IF_{c}', {}, **A.CASOS[f'E_{c}'])
    ax[0].plot(t*1e6, (y['TOMA']-y['PET'])/1e3, color=cor, ls=ls, lw=1.2, label=l); ax[1].plot(t*1e6, y['i:CORAC'], color=cor, ls=ls, lw=1.2)
ax[0].set(ylabel='Tensão fase–PE (kV)', xlim=(0, 20)); ax[1].set(ylabel='Corrente no tórax (A)', xlabel='Tempo (µs)')
for a, s in zip(ax, ('(a) Tomada', '(b) Tórax')): a.set_title(s, fontsize=9); a.grid(axis='y', color='.9', lw=.6)
ax[0].legend(frameon=False); f.savefig(O/'figs'/'fig_induzida.pdf'); f.savefig(B/'resultados'/'fig_induzida.png', dpi=250)
def n(x, d=3):
    e = int(np.floor(np.log10(abs(x))))
    if e < -2: return f'\\num{{{x/10**e:.{d-1}f}e{e}}}'
    return f'\\num{{{round(x, d-1-e):.{max(d-1-e, 0)}f}}}'
L = [r'\begin{tabular}{@{}llccccc@{}}', r'\toprule', r' & & $I_\text{pico}$ & $Q$ & $\int i^2\,dt$ & $V_\text{tom}$ & $V_\text{qd}$ \\', r'Piso & DPS & (A) & (\si{\micro\coulomb}) & (\si{\ampere\squared\second}) & (kV) & (kV) \\', r'\midrule']
for p, t in (('S', 'Remota'), ('E', 'Equip.')):
    if p == 'E': L.append(r'\midrule')
    for j, (c, s) in enumerate((('semND', 'Sem'), ('entrada', 'Entrada'), ('tomada', 'Tomada'), ('ambos', 'Ambos'))):
        m = R[f'base|{p}_{c}']; L.append(f"{t if j == 0 else ''} & {s} & {n(m['Ipk'])} & {n(m['Q']*1e6)} & {n(m['I2t'], 2)} & {n(m['Vtom']/1e3, 2)} & {n(m['Vqd']/1e3, 2)} \\\\")
(O/'tabelas'/'induzida.tex').write_text('\n'.join(L+[r'\bottomrule', r'\end{tabular}'])+'\n', 'utf-8')
S = {'base': 'Caso-base', 'y100': 'Raio a \\SI{100}{\\metre} da linha', 'y200': 'Raio a \\SI{200}{\\metre} da linha', 'casa': 'Raio em frente à casa', 'i100': '\\SI{100}{\\kilo\\ampere} a \\SI{110}{\\metre}', 'subs': 'Descarga subsequente',
     'beta3': 'Velocidade de $c/3$', 'solo': 'Com elevação do solo', 'casa2': 'Terra da casa: \\SI{2}{\\ohm}', 'casa50': 'Terra da casa: \\SI{50}{\\ohm}', 'bt300': 'Rede BT de \\SI{300}{\\metre}', 'int40': 'Fiação interna de \\SI{40}{\\metre}'}
L = [r'\begin{tabular}{lcccccccccc}', r'\toprule', r' & \multicolumn{4}{c}{Terra remota} & \multicolumn{4}{c}{Equipotencializado} & \multicolumn{2}{c}{Um só DPS (kV)} \\', r'\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-11}',
     r' & \multicolumn{2}{c}{Sem DPS} & \multicolumn{2}{c}{DPS duplo} & \multicolumn{2}{c}{Sem DPS} & \multicolumn{2}{c}{DPS duplo} & Entrada: & Tomada: \\', 'Variação' + r' & $Q$ & $\int i^2\,dt$'*4 + r' & $V_\text{tom}$ & $V_\text{qd}$ \\', r'\midrule']
for v, s in S.items():
    L.append(f'{s} & ' + ' & '.join(f"{n(R[v+'|'+c]['Q']*1e6)} & {n(R[v+'|'+c]['I2t'], 2)}" for c in ('S_semND', 'S_ambos', 'E_semND', 'E_ambos')) + f" & {n(R[v+'|E_entrada']['Vtom']/1e3, 2)} & {n(R[v+'|E_tomada']['Vqd']/1e3, 2)} \\\\")
    if v == 'base': L.append(r'\midrule')
(O/'tabelas'/'sens_induzida.tex').write_text('\n'.join(L+[r'\bottomrule', r'\end{tabular}'])+'\n', 'utf-8')
