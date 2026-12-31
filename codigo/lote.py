from concurrent.futures import ThreadPoolExecutor
import sistema as M
def lote(casos, n=6):
    """Roda varios casos em paralelo; devolve {nome: metricas ou erro}."""
    for k in casos.values():
        c={**M.DEF,**k}; M.jmarti('mv',c['L_mv1']); M.jmarti('mv',c['L_mv2']); M.jmarti('lv',c['L_lv'])
    def f(a):
        try: return a[0], M.metrics(*M.solve(a[0],**a[1]))
        except Exception as e: return a[0], str(e)[-900:]
    with ThreadPoolExecutor(n) as ex: return dict(ex.map(f,casos.items()))
