"""Compara os casos rodados pela interface do ATPDraw com os decks validados (resultados/tabela.csv)."""
import csv, re
from pathlib import Path
import numpy as np
R = Path('C:/EMTP/atpdraw/results')

def coracao(n):
    """Corrente do coracao: ultima chave MEASURING do .atp = ultima coluna do .pl4 (nativo)."""
    sw = re.findall(r'^  (\S+?) *(X\S+) +MEASURING', (R / f'{n}.atp').read_text('latin1'), re.M)
    b = (R / f'{n}.pl4').read_bytes(); nv = 2 + len(sw)
    a = np.frombuffer(b, '<f4', offset=len(b) - 100000 * 4 * (nv + 1)).reshape(-1, nv + 1)
    assert abs(a[-1, 0] - 1e-3) < 1e-7 and np.allclose(np.diff(a[:, 0].astype(float)), 1e-8, atol=2e-10)
    return a[:, 0].astype(float), a[:, -1].astype(float)

if __name__ == '__main__':
    print(f'{"caso":13}{"Ipk draw/ref (A)":>20}{"Qabs draw/ref (uC)":>22}{"E draw/ref (J)":>22}{"dif max":>9}')
    for L in csv.DictReader(open(Path(__file__).parents[1] / 'resultados/tabela.csv', encoding='utf-8-sig'), delimiter=';'):
        n = L['caso']
        if not re.match(r'(T0|T10|EQ10)_', n): continue
        t, i = coracao(n)
        v = (np.abs(i).max(), np.trapezoid(np.abs(i), t) * 1e6, 300 * np.trapezoid(i * i, t))
        w = [float(L[k]) for k in ('I_pico_coracao_A', 'Q_abs_uC', 'E_coracao_J')]
        print(f'{n:13}' + ''.join(f'{a:12.4g} /{b:8.4g}' for a, b in zip(v, w)) + f'{100 * max(abs(a / b - 1) for a, b in zip(v, w)):8.2f}%')
