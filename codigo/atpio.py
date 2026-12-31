"""Utilitarios: cartoes ATP, execucao do tpbigG e leitura de .pl4."""
import os, shutil, struct, subprocess, tempfile
from pathlib import Path
import numpy as np

GNU = Path(r'C:\ATP\ATP\GNUATP')
WORK = Path(os.environ.get('ATP_WORK', Path(tempfile.gettempdir()) / 'atp_corpo'))


def num(x, w):
    """Numero em no maximo w colunas, sempre com ponto decimal."""
    for p in range(12, 0, -1):
        s = f'{x:.{p}G}'
        if 'E' in s:
            m, e = s.split('E')
            s = f"{m if '.' in m else m + '.'}E{int(e)}"
        elif '.' not in s:
            s += '.'
        if len(s) <= w:
            return s.rjust(w)
    raise ValueError(x)


def rlc(a, b, r=0, l=0, c=0, out=0):
    """Ramo serie em $VINTAGE,1: R [ohm], L [mH], C [uF]."""
    f = lambda v: num(v, 16) if v else ' ' * 16
    return f"  {a:<6}{b:<6}{'':12}{f(r)}{f(l)}{f(c)}{'':5}{out if out else ' '}"


def r92(a, b, pts):
    """Resistor nao linear tipo 92, linear por partes (flag 4444)."""
    s = [f"92{a:<6}{b:<6}{'':24} 4444.", ' ' * 47 + '-1.']
    s += [num(i, 25) + num(v, 25) for i, v in pts] + ['            9999']
    return s


def meter(a, b, out=1):
    """Chave de medicao de corrente."""
    return f"  {a:<6}{b:<6}{'':40}MEASURING{'':16}{out}"


def run(name, text):
    d = WORK / name
    d.mkdir(parents=True, exist_ok=True)
    for f in ('startup', 'listsize.dat', 'graphics', 'graphics.aux'):
        shutil.copy(GNU / f, d / f)
    # pl4 no formato NEWPL4=2 (Pisa), que a funcao pl4() abaixo le
    st = (d / 'startup').read_text('latin1').splitlines()
    k = next(i for i, x in enumerate(st) if 'NEWPL4' in x) + 1
    st[k] = st[k][:16] + '       2' + st[k][24:]
    (d / 'startup').write_text('\n'.join(st) + '\n', 'latin1')
    for f in d.glob('*.pl4'):
        f.unlink()
    (d / f'{name}.atp').write_text(text, encoding='ascii', newline='\r\n')
    subprocess.run([str(GNU / 'tpbigG.exe'), 'disk', f'{name}.atp', 's', '-r'], cwd=d,
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=300,
                   env={**os.environ, 'GNUDIR': str(d) + '\\'})
    return d


def pl4(path):
    b = Path(path).read_bytes()
    nv = struct.unpack('<L', b[48:52])[0] // 2
    end = struct.unpack('<L', b[56:60])[0] - 1
    names = []
    for i in range(nv):
        h = b[80 + 16 * i:96 + 16 * i].decode('latin1')
        names.append((h[3], h[4:10].strip(), h[10:16].strip()))
    off = 80 + 16 * nv
    n = (end - off) // (4 * (nv + 1))
    a = np.frombuffer(b, '<f4', n * (nv + 1), off).reshape(n, nv + 1)
    return a[:, 0].astype(float), names, a[:, 1:].astype(float)
