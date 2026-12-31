"""Pre-calcula em paralelo os campos usados por induzida_atp.VAR."""
from concurrent.futures import ProcessPoolExecutor
import induzida_atp as A
def f(a): A.injecoes(l_bt=a[0], **dict(a[1])); return a
if __name__ == '__main__':
    s = {(1e3*kw.get('l_bt', .1), tuple(sorted(i.items()))) for i, kw in A.VAR.values()}
    with ProcessPoolExecutor(4) as ex: print(len(list(ex.map(f, s))), 'campos')
