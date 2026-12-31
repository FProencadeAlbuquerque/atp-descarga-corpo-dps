import sys, json
from modelo import *
A = DPS['ambos']; EN = DPS['entrada']; ND = dict(vf_qd=0, vf_tom=0); P = dict(piso='pe')
base = {'Ssem': {}, 'Samb': A, 'Esem': P, 'EsemND': {**P, **ND}, 'Eent': {**P, **EN}, 'Etom': {**P, **DPS['tomada']}, 'EtomND': {**P, **ND, **DPS['tomada']}, 'Eamb': {**P, **A}}
var = {'base': {}, 'dt/2': dict(dt=5e-9), 'tmax3': dict(tmax=3e-3), 'casa2': dict(r_casa=2.), 'casa50': dict(r_casa=50.), 'trafo5': dict(r_trafo=5.),
       'int40': dict(l_int=40.), 'lead0': dict(lead=0.), 'lead2': dict(lead=2.), 'semPele': dict(vf_pele=0), 'i10': dict(ipk=10e3), 'i100': dict(ipk=100e3),
       'vaos6': dict(n_vaos=6), 'vfmt250': dict(vf_mt=250e3), 'pe1k': dict(r_pe=1000.), 'bt300': dict(l_bt=.3)}
if __name__ == '__main__':
    R = lote({f'{v}|{b}'.replace('/', '').replace('|', '_'): {**base[b], **var[v]} for v in var for b in base}, 8)
    print(f'{"":9}' + ''.join(f'{b:>25}' for b in base)); print('   Ipk[A] / Q[uC] / I2t[A2s] / Vtom[kV]')
    for v in var:
        s = f'{v:9}'
        for b in base:
            m = R[f'{v}_{b}'.replace('/', '')]
            s += f"{m['Ipk']:7.3g}{m['Q']*1e6:7.4g}{m['I2t']:8.2g}{m['Vtom']/1e3:5.1f}".rjust(28) if not isinstance(m, str) else 'ERRO'.rjust(28)
            if isinstance(m, str): print(v, b, m[-300:])
        print(s)
