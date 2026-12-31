"""Compara os casos I*/IR* rodados pela interface do ATPDraw com os decks de induzida_atp.py (resultados/induzida.json)."""
import json
import numpy as np
from confere_caso import draw
from sistema import BASE

if __name__ == '__main__':
    R = json.load(open(BASE/'resultados'/'induzida.json')); pior = 0
    print(f'{"caso":13}{"Ipk [A] draw/deck":>20}{"Q [uC] draw/deck":>22}{"I2t [A2s] draw/deck":>24}{"dif max":>10}')
    for t, v in (('I', 'base'), ('IR', 'solo')):
        for k, m in R.items():
            if not k.startswith(v+'|'): continue
            n = t+k.split('|')[1]; x, i = draw(n)
            a = np.abs(i).max(), np.trapezoid(np.abs(i), x)*1e6, np.trapezoid(i*i, x); b = m['Ipk'], m['Q']*1e6, m['I2t']
            d = max(abs(p/q-1) for p, q in zip(a, b))*100; pior = max(pior, d)
            print(f'{n:13}' + ''.join(f'{p:12.4g} /{q:8.4g}' for p, q in zip(a, b)) + f'{d:9.2f}%')
    print(f'maior diferenca: {pior:.2f}%')
