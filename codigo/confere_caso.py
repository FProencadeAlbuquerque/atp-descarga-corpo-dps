"""Compara os casos S_*/E_* rodados pela interface do ATPDraw com os decks de modelo.py."""
import re
from pathlib import Path
import numpy as np
import modelo as M
R = Path('C:/EMTP/atpdraw/results')

def draw(n):
    a = (R / f'{n}.atp').read_text('latin1'); b = (R / f'{n}.pl4').read_bytes()
    nv = 4 + a.count('MEASURING'); y = np.frombuffer(b, '<f4', offset=len(b) - 400000*(nv+1)).reshape(-1, nv+1).astype(float)
    assert abs(y[-1, 0] - 1e-3) < 1e-7
    return y[:, 0], y[:, -1]                    # torax = ultima chave MEASURING

if __name__ == '__main__':
    ref = M.lote(M.CASOS)
    print(f'{"caso":11}{"Ipk [A] draw/deck":>20}{"Q [uC] draw/deck":>22}{"I2t [A2s] draw/deck":>24}')
    for n, m in ref.items():
        t, i = draw(n)
        v = np.abs(i).max(), np.trapezoid(np.abs(i), t)*1e6, np.trapezoid(i*i, t)
        print(f'{n:11}' + ''.join(f'{a:12.4g} /{b:8.4g}' for a, b in zip(v, (m['Ipk'], m['Q']*1e6, m['I2t']))))
