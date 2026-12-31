"""Efeito do modelo do DPS: IEEE adaptado (BT), IEEE com curva e formulas de AT, e resistor nao linear."""
import csv, json
import numpy as np
import spd_model as S, modelo as M, ajuste_dps as AJ, induzida_atp as A, sistema
from atpio import rlc, r92
B = sistema.BASE; orig = S.cards; F = S.formulas()
def at(node, pre, par, kind='fitted', gnd='', lead=0.0):
    return orig(node, pre, dict(par, L1=F['L1'], C=F['C']*1e-3, k1=1.), 'scaled', gnd, lead)
def resistivo(node, pre, par, kind='fitted', gnd='', lead=0.0):
    a = node; o = ['$VINTAGE,1']                       # so a curva medida; condutores externos continuam
    if lead: a = f'{pre}A'; o += [rlc(node, a, l=lead*1e-3), rlc(node, a, r=14*lead*1e-6/par['dt'])]
    return o + ['$VINTAGE,0'] + r92(a, gnd, S.points('fitted', dict(par, k1=1.))[1])
if __name__ == '__main__':
    par = json.load(open(B/'resultados'/'dps_ajuste.json'))['par']; out = {}
    for nome, f in (('BT', orig), ('AT', at), ('R', resistivo)):
        S.cards = f
        e = AJ.all_metrics(par, 'fitted', '_'+nome)
        out[nome] = dict(bancada={w: [100*(e[w][k]/AJ.WAVES[w][n]-1) for n, k in ((4, 'VM'), (5, 'VR'), (6, 'E'))] for w in e},
                         direta=M.lote({f'{nome}{k}': M.CASOS[k] for k in ('S_entrada', 'S_ambos', 'E_entrada', 'E_ambos')}),
                         induzida=A.lote({f'{nome}{k}': (A.VAR['base'][0], {**A.VAR['base'][1], **A.CASOS[k]}) for k in ('S_entrada', 'S_ambos', 'E_entrada', 'E_ambos')}))
        print(nome, 'erro % (Vmax, Vres, E):', {w: [round(x, 1) for x in v] for w, v in out[nome]['bancada'].items()})
        for g in ('direta', 'induzida'):
            for k, m in out[nome][g].items(): print('  ', g, k, m[-300:] if isinstance(m, str) else f"I {m['Ipk']:.3g} A  Q {m['Q']*1e6:.4g} uC  I2t {m['I2t']:.3g}  Vtom {m['Vtom']:.0f}  Vqd {m['Vqd']:.0f} V")
    S.cards = orig
    json.dump(out, open(B/'resultados'/'compara_modelos.json', 'w'), indent=1)
