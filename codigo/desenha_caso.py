"""Desenha no ATPDraw (.acp) o caso coerente de modelo.py."""
import modelo as M, spd_model as S
from desenha import Desenho, lcc
import sistema

def monta(dest, fontes=None, **kw):
    """fontes: cartoes tipo 12 da tensao induzida (ligados aos nos FIM, P0, P1, P2, MT, BT e QD); sem elas, descarga direta."""
    c = {**M.DEF, **kw}; d = Desenho(c['dt'], c['tmax']); C, W = d.comp, d.fio; H, V = 0, 270; NM = (lambda **k: k) if fontes else (lambda **k: None)
    R = lambda x, y, r, a=H, **k: C('RESISTOR', x, y, a, {0: r}, **k)
    L = lambda x, y, l, a=H, **k: C('IND_RP', x, y, a, {0: l}, **k)
    K = lambda x, y, q, a=H, **k: C('CAP_RS', x, y, a, {0: q}, **k)
    G = lambda x, y, v, a=H: C('SWITCHVC', x, y, a, {0: -1., 1: 1., 2: 0., 3: v or 1e9})   # v=0: sem disrupcao
    def par(x, y, *el):
        for i, e in enumerate(el):
            q = y + (0, -30, 30)[i]; e(x, q)
            if i: W((x-20, y), (x-20, q)); W((x+20, y), (x+20, q))
    y = 5000; YA, YN = 4890, 4910                    # ordem das fases no separador girado
    # ---- MT ----
    C('RLC3', 3700, y, 180, {k: v for i in range(3) for k, v in ((3*i, 450.), (3*i+1, 0.), (3*i+2, 0.))}, terra=[1], nomes=NM(IN1='FIM'))
    W((3720, y), (3740, y), f=3); lcc(d, 3760, y, 'mv', 1., 'LMT0'); W((3780, y), (3820, y), f=3)
    for k in range(3):
        p = 3820 + 240*k
        W((p, y), (p+100, y), f=3); lcc(d, p+120, y, 'mv', c['vao'], f'VAO{k+1}'); W((p+140, y), (p+240, y), f=3)
        W((p, y), (p, 5060), (p+10, 5060), f=3); C('SPLITTER', p+30, 5060, nomes=NM(**{q: f'P{k}' for q in ('IN', 'OUTA', 'OUTB', 'OUTC')}))
        for j, q in enumerate((5030, 5060, 5090)):
            W((p+50, 5050+10*j), (p+70, q)); G(p+90, q, c['vf_mt'])
        W((p+110, 5030), (p+110, 5060), (p+110, 5090), (p+110, 5110)); R(p+110, 5130, c['r_poste'], V, terra=[1])
    if fontes: d.cartoes(4100, 4860, fontes)
    else:
        W((3820, y), (3820, 4900), (3840, 4900), f=3); C('SPLITTER', 3860, 4900)
        W((3880, 4910), (3920, 4910)); C('PROBE_I', 3940, 4910, 180); W((3960, 4910), (3980, 4910))
        C('HEIDLER', 4000, 4910, 180, {1: c['ipk']*32.37/30, 2: -11208.2, 3: -783386.4, 4: 0., 5: 0., 6: 1e3}, rot='Descarga')
        W((3920, 4910), (3920, 4920)); R(3920, 4940, 1e3, V, terra=[1])
    # ---- para-raios de MT (retorno no neutro) ----
    o = -580
    W((5120+o, y), (5300+o, y), f=3); W((5120+o, y), (5120+o, 5080), (5140+o, 5080), f=3); C('SPLITTER', 5160+o, 5080, nomes=NM(**{q: 'MT' for q in ('IN', 'OUTA', 'OUTB', 'OUTC')}))
    iv = [2e-9, 100., 1e3, 3e3, 1e4, 2e4]
    v0 = [37400., 45e3, 48600., 51200., 55200., 59e3]; v1 = [28e3, 36400., 4e4, 42600., 46600., 50400.]
    for k in range(3):
        q = 5160 + 100*k; X = lambda x: x+o
        W((X(5180), 5070+10*k), (X(5240), q)); W((X(5240), q), (X(5240), q+10)); R(X(5240), q+30, 1e6, V)
        W((X(5240), q), (X(5260), q)); L(X(5280), q, .00016); W((X(5300), q), (X(5320), q)); W((X(5320), q), (X(5320), q+10))
        C('NLRES92', X(5320), q+30, V, pts=list(zip(iv, v0))); W((X(5320), q), (X(5340), q)); L(X(5360), q, .00049)
        W((X(5380), q), (X(5400), q)); W((X(5400), q), (X(5400), q+10)); C('NLRES92', X(5400), q+30, V, pts=list(zip(iv, v1)))
        W((X(5240), q+50), (X(5320), q+50), (X(5400), q+50), (X(5440), q+50))
    W((4860, 5410), (4860, 5310), (4860, 5210), (4860, 5200), (5060, 5200))
    # ---- trafo ----
    C('RLC3', 4740, y, 0, {k: v for i in range(3) for k, v in ((3*i, 80.), (3*i+1, .033), (3*i+2, .4e-3))}, rot='Trafo')
    W((4760, y), (4900, y), (4900, 5080), (4920, 5080), f=3); C('SPLITTER', 4940, 5080)
    for k, q in enumerate((5060, 5100, 5140)):
        W((4960, 5070+10*k), (5020, q)); C('RLC', 5040, q, 0, {0: 5.5, 1: .017, 2: 0.})
    W((5060, 5060), (5060, 5100), (5060, 5140), (5060, 5200), (5060, 5210)); R(5060, 5230, c['r_trafo'], V, terra=[1], rot='Neutro')
    # ---- BT: A, B, N ----
    # 1 mohm separa os nomes de no dos dois separadores (o ATPDraw usa raiz + letra de fase)
    W((4960, 5070), (4960, YA), (5100, YA)); W((4960, 5080), (4980, 5060), (4980, 4900), (5100, 4900)); W((5060, 5060), (5060, YN), (5180, YN))
    for q in (YA, 4900): R(5120, q, 1e-3); W((5140, q), (5180, q))
    C('SPLITTER', 5200, 4900, 180, nomes=NM(**{q: 'BT' for q in ('IN', 'OUTA', 'OUTB', 'OUTC')})); W((5220, 4900), (5240, 4900), f=3); lcc(d, 5260, 4900, 'lv', c['l_bt'], 'LBT'); W((5280, 4900), (5320, 4900), f=3)
    C('SPLITTER', 5340, 4900, nomes=NM(**{q: 'QD' for q in ('IN', 'OUTA', 'OUTB', 'OUTC')}))
    # ---- quadro ----
    A, B, N = 4840, 4900, 4960
    W((5360, 4890), (5400, A), (5440, A), (5540, A), (5660, A), (5780, A), (6200, A), (6240, 4890))
    W((5360, 4900), (5600, B), (5720, B), (5800, B), (6240, B)); W((5360, 4910), (5400, N), (5480, N), (6200, N), (6240, 4910))
    W((5480, N), (5480, 5050), (5540, 5050), (5600, 5050), (5660, 5050), (5720, 5050), (5750, 5050), (5750, 5420), (5710, 5420))
    W((5480, 5050), (5480, 5060)); R(5480, 5080, c['r_casa'], V, terra=[1], rot='Terra da casa')
    for x, t in ((5540, A), (5600, B)): W((x, t), (x, 4990)); C('RLC', x, 5010, V, {0: 100., 1: 100., 2: 0.}); W((x, 5030), (x, 5050))
    for x, t in ((5660, A), (5720, B)): W((x, t), (x, 4990)); G(x, 5010, c['vf_qd'], V); W((x, 5030), (x, 5050))
    for x, q, w in ((5440, 4800, A), (5710, 5380, 5420)): C('PROBE_V', x, q); W((x, q+20), (x, w))
    # ---- fiacao interna A, B, PE ----
    C('SPLITTER', 6260, 4900, 180); W((6280, 4900), (6300, 4900), f=3)
    C('LINEZT_3', 6320, 4900, 0, {0: .007, 1: .007, 2: round(M.Z1), 3: round(M.Z0), 4: 2.0e8, 5: 2.9e8, 6: c['l_int'], 7: 1., 8: 0.}, rot='Fiacao')
    W((6340, 4900), (6360, 4900), f=3); C('SPLITTER', 6380, 4900)
    W((6400, 4890), (6440, A), (6500, A), (6540, A), (6660, A), (7100, A), (7120, A)); W((6400, 4900), (6600, B), (6680, B)); W((6400, 4910), (6440, N), (6480, N))
    W((6480, N), (6480, 5050), (6540, 5050), (6600, 5050), (6630, 5050), (6630, 5420), (6590, 5420))
    for x, t in ((6540, A), (6600, B)): W((x, t), (x, 4990)); G(x, 5010, c['vf_tom'], V); W((x, 5030), (x, 5050))
    for x, q, w in ((6500, 4800, A), (6590, 5380, 5420)): C('PROBE_V', x, q); W((x, q+20), (x, w))
    # ---- DPS modelo IEEE ----
    def dps(x, q, xt, yt):
        p = M.SPD; a0, a1 = S.points('fitted', p); ld = p['LD'] + c['lead']
        W((xt, yt), (xt, q), (x, q)); C('PROBE_I', x+20, q); W((x+40, q), (x+60, q))
        par(x+80, q, lambda a, b: L(a, b, ld*1e-3), lambda a, b: R(a, b, 14*ld*1e-6/p['dt'])); W((x+100, q), (x+120, q))
        par(x+140, q, lambda a, b: L(a, b, p['L0']*1e-3), lambda a, b: R(a, b, p['R0'])); W((x+160, q), (x+180, q), (x+220, q), (x+240, q))
        W((x+180, q), (x+180, q+10)); C('RLC', x+180, q+30, V, {0: .01, 1: 0., 2: p['C']*1e-3})
        W((x+220, q), (x+220, q+10)); C('NLRES92', x+220, q+30, V, pts=a0)
        par(x+260, q, lambda a, b: L(a, b, p['L1']*1e-3), lambda a, b: R(a, b, p['R1'])); W((x+280, q), (x+300, q), (x+300, q+10))
        C('NLRES92', x+300, q+30, V, pts=a1); W((x+180, q+50), (x+220, q+50), (x+300, q+50), (x+340, q+50))
    for on, x, ta, tb, g in ((c['entrada'], 5840, 5780, 5800, 5750), (c['tomada'], 6720, 6660, 6680, 6630)):
        if on:
            dps(x, 5220, ta, A); dps(x, 5330, tb, B); W((x+340, 5270), (x+340, 5380), (x+340, 5420), (g, 5420))
    # ---- corpo ----
    pele = lambda x, q: par(x, q, lambda a, b: R(a, b, 1e4), lambda a, b: K(a, b, .25), lambda a, b: G(a, b, c['vf_pele']))
    pele(7140, A); W((7160, A), (7180, A)); R(7200, A, 200., rot='Braco'); W((7220, A), (7240, A)); R(7260, A, 300., rot='Torax'); W((7280, A), (7300, A))
    C('PROBE_I', 7320, A); W((7340, A), (7360, A))
    for j, q in enumerate((4780, 4900)):
        W((7360, A), (7360, q), (7380, q)); R(7400, q, 300., rot='Perna'); W((7420, q), (7440, q)); pele(7460, q); W((7480, q), (7500, q))
        R(7520, q, c['r_pe'], terra=[] if c['piso'] == 'pe' else [1], nomes=NM(From=f'PLA{j+1}'))
    if c['piso'] == 'pe': W((7540, 4780), (7540, 4900), (7540, 5480), (5750, 5480), (5750, 5420))
    d.salva(dest)

def fontes_atp(arq):
    """Cartoes tipo 12 de um deck de atp/induzida, com os nomes de no do desenho (fases A, B, C)."""
    q = {'BTN': 'BTC', 'PE': 'QDC'}; o = ['/SOURCE']    # sem fonte no desenho o ATPDraw nao escreve o cabecalho
    for l in arq.read_text('ascii').splitlines():
        if l.startswith('12'): n = l[2:8].strip(); o.append('12' + q.get(n, n).ljust(6) + l[8:])
    return o


if __name__ == '__main__':
    ND = dict(vf_qd=0, vf_tom=0); B = sistema.BASE; CASOS = {**M.CASOS, 'S_semND': ND, 'E_semND': dict(piso='pe', **ND)}
    for n, k in CASOS.items():
        if n not in M.CASOS or '--tudo' in __import__('sys').argv: monta(B / 'atpdraw' / f'{n}.acp', **k)      # os demais ja foram conferidos
        for t in ('I', 'IR'): (B / 'atpdraw' / 'induzida').mkdir(exist_ok=True); monta(B / 'atpdraw' / 'induzida' / f'{t}{n}.acp', fontes_atp(B / 'atp' / 'induzida' / f'{t}{n}.atp'), **k)
