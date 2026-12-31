"""Gera projetos graficos do ATPDraw (.acp) com o circuito de sistema.py."""
import re, struct, sys, zipfile
from pathlib import Path
import sistema as M, spd_model as S
from atpio import WORK

MOD = {f.stem: f.read_bytes() for f in (Path(__file__).parent / 'modelos').glob('*.bin')}
I = lambda v: struct.pack('<i', v)


class Desenho:
    def __init__(s, dt, tmax):
        h = bytearray(MOD['cabecalho']); h[18:26] = struct.pack('<d', dt); h[26:34] = struct.pack('<d', tmax)
        s.h, s.rec = h, []

    def comp(s, tipo, x, y, ang=0, val=(), terra=(), rot='', pts=None, saida=None, nomes=None):
        """val: {ordem do parametro: valor}; terra: ordem dos nos aterrados."""
        b = bytearray(MOD[tipo]); nm = 33 + b[29]
        assert b[33:nm] == (tipo + '.SUP').encode()
        nrot = struct.unpack_from('<I', b, nm)[0]
        p0 = nm + 4 + nrot + 8                       # x, y, angulo
        b[p0:p0 + 12] = I(x) + I(y) + I(ang)
        # parametros: valor(8) 01 dd dd ... min max def nome(13) unidade(13); passo 75
        par = P[tipo]
        for k, v in dict(val).items():
            o = p0 + par[0] + 75 * k
            b[o:o + 8] = struct.pack('<d', v)
        if min(par[1]) > 0:                          # componentes de dois nos: define a terra dos dois
            for k, o in enumerate(par[1]):
                o += p0; g = k in terra
                assert b[o] in (0, 5, 6) and b[o + 39] in (0, 1)
                if g: b[o:o + 7] = b'\0' + b' ' * 6   # nome: comprimento + 6 caracteres
                elif b[o + 39]: b[o:o + 7] = b'\6XX0001'  # provisorio; o ATPDraw renomeia
                b[o + 39] = g
        for k, v in (nomes or {}).items():           # rotulo do terminal: nome do no; o ATPDraw so renomeia os XX* e X0*
            o = b.find(bytes([len(k)]) + k.encode() + b'\0', p0) - 7; assert o > 0, k
            b[o:o + 7] = bytes([len(v)]) + v.encode().ljust(6); b[o + 37] = 1    # UserNamed
        if pts:                                      # curva V-I do NLRES92: contagem u32 + pares
            n0 = len(b) - 12 * 9 - 4
            assert struct.unpack_from('<I', b, n0)[0] == 12
            b = b[:n0] + struct.pack('<I', 2 * len(pts)) + b''.join(b'\0' + struct.pack('<d', v) for q in pts for v in q)
        if rot or nrot:
            b[nm:nm + 4 + nrot] = struct.pack('<I', len(rot)) + rot.encode('latin1')
        s.rec.append(bytes(b))

    def fio(s, *pts, f=1):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            r = bytearray(MOD['conexao']); r[27:43] = I(a) + I(b) + I(c) + I(d); r[25] = f
            s.rec.append(bytes(r))

    def cartoes(s, x, y, linhas, secao=6):
        """Componente Additional: insere cartoes de texto na secao dada do .atp (6 = SOURCE)."""
        s.comp('ADDITIONAL', x, y); b = s.rec[-1]; i = b.find(b'\x04Kind') - 36
        o = len(MOD['ADDITIONAL']) - 31; t = '\r\n'.join(linhas).encode('ascii')
        assert struct.unpack_from('<I', b, o)[0] == 26
        s.rec[-1] = (b[:i] + struct.pack('<d', secao) + b[i + 8:o] + I(len(t)) + t + b'\0').replace('REQ'.encode('utf-16le'), 'SRC'.encode('utf-16le'))

    def salva(s, dest):
        h = bytearray(s.h); h[6:10] = struct.pack('<I', len(s.rec))
        dest = Path(dest)
        with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(dest.stem + '.$$$', bytes(h) + b''.join(s.rec) + MOD['fim'])


def _mapa(tipo):
    """Deslocamentos (relativos a x) do 1o parametro e dos nos."""
    b = MOD[tipo]; nm = 33 + b[29]; p0 = nm + 4 + struct.unpack_from('<I', b, nm)[0] + 8
    first = {'RESISTOR': b'\x01R\0', 'IND_RP': b'\x01L\0', 'CAP_RS': b'\x01C\0', 'RLC': b'\x01R\0', 'RLC3': b'\x03R_1', 'LINEZT_1': b'\x01R\0',
             'HEIDLER': b'\x03U/I', 'LCC': b'\x06Length', 'NLRES92': b'\x06NFLASH', 'LINEZT_3': b"\x03R'+", 'SWITCHVC': b'\x04T-cl'}.get(tipo)
    i = b.find(first, p0) - 36 - p0 if first else None
    labs = {'RLC3': (b'\x03IN1', b'\x04OUT1'), 'LINEZT_3': (b'\x03IN1', b'\x04OUT1'), 'SWITCHVC': (b'\x03SWF', b'\x03SWT')}.get(tipo, (b'\x04From', b'\x02To'))
    return i, [b.find(q, p0) - 7 - p0 for q in labs]


P = {t: _mapa(t) for t in MOD if t not in ('cabecalho', 'conexao', 'fim')}


def lcc(d, x, y, kind, km, rot):
    """Linha JMarti: geometria, comprimento e texto punch ja calculado."""
    g = M.MV if kind == 'mv' else M.LV
    d.comp('LCC', x, y, val={0: km, 1: .1, 2: 100.}, rot=rot)
    b = bytearray(d.rec[-1]); t = lambda v, i: v[i] if isinstance(v, tuple) else v
    for i, (h, v, m) in enumerate(((-1.5, 10., 8.), (0., 10., 8.), (1.5, 10., 8.))):
        pk = lambda *v: b'\0'.join(struct.pack('<d', q) for q in v)
        old = pk(.9, .25, .2, h, v, m)
        assert b.count(old) == 1, (i, b.count(old))
        o = b.find(old)
        b[o:o + len(old)] = pk(g['r'], g['rdc'], .2, g['x'][i], t(g['h'], i), t(g['mid'], i))
    M.jmarti(kind, km)
    n = f'l{kind}{km:g}'.replace('.', '')
    txt = next(f for f in (WORK / n).iterdir() if f.suffix.lower() == '.pch').read_text('latin1')
    txt = '\r\n'.join(x for x in txt.splitlines() if not x.startswith('$')).encode('latin1') + b'\r\n'
    q = b.find(b'C  <++++++>'); L = struct.unpack_from('<I', b, q - 4)[0]
    d.rec[-1] = bytes(b[:q - 4] + struct.pack('<I', len(txt)) + txt + b[q + L:])


def monta(dest, **kw):
    c = {**M.DEF, **kw}; d = Desenho(c['dt'], c['tmax']); C, W = d.comp, d.fio
    H, V = 0, 270                                    # V: no 'From' em cima, 'To' embaixo
    R = lambda x, y, r, a=H, **k: C('RESISTOR', x, y, a, {0: r}, **k)
    L = lambda x, y, l, a=H, **k: C('IND_RP', x, y, a, {0: l}, **k)      # mH
    K = lambda x, y, q, a=H, **k: C('CAP_RS', x, y, a, {0: q}, **k)      # uF

    def par(x, y, comp1, comp2):
        """Dois elementos em paralelo na horizontal (o 2o fica 30 acima)."""
        comp1(x, y); comp2(x, y - 30)
        W((x - 20, y), (x - 20, y - 30)); W((x + 20, y), (x + 20, y - 30))

    # ---- MT ----
    y = 5000; rv = 450. if c['far'] == 'match' else 1e7
    C('RLC3', 4700, y, 180, {k: v for i in range(3) for k, v in ((3*i, rv), (3*i+1, 0.), (3*i+2, 0.))}, terra=[1])
    W((4720, y), (4740, y), f=3); lcc(d, 4760, y, 'mv', c['L_mv2'], 'MT2'); W((4780, y), (4820, y), f=3)
    W((4820, y), (5040, y), f=3); lcc(d, 5060, y, 'mv', c['L_mv1'], 'MT1'); W((5080, y), (5120, y), f=3)
    W((5120, y), (5300, y), f=3)
    W((4820, y), (4820, 4900), (4840, 4900), f=3); C('SPLITTER', 4860, 4900)
    W((4880, 4910), (4920, 4910)); C('PROBE_I', 4940, 4910, 180); W((4960, 4910), (4980, 4910))
    C('HEIDLER', 5000, 4910, 180, {1: c['ipk']*32.37/30, 2: -11208.2, 3: -783386.4, 4: 0., 5: 0., 6: 1e3}, rot='Descarga')
    W((4920, 4910), (4920, 4920)); R(4920, 4940, 1e3, V, terra=[1])
    # para-raios de MT
    W((5120, y), (5120, 5080), (5140, 5080), f=3); C('SPLITTER', 5160, 5080)
    iv = [2e-9, 100., 1e3, 3e3, 1e4, 2e4]
    v0 = [37400., 45e3, 48600., 51200., 55200., 59e3]; v1 = [28e3, 36400., 4e4, 42600., 46600., 50400.]
    for k in range(3):
        q = 5160 + 100*k
        W((5180, 5070 + 10*k), (5240, q)); W((5240, q), (5240, q+10)); R(5240, q+30, 1e6, V)
        W((5240, q), (5260, q)); L(5280, q, .00016); W((5300, q), (5320, q)); W((5320, q), (5320, q+10))
        C('NLRES92', 5320, q+30, V, pts=list(zip(iv, v0))); W((5320, q), (5340, q)); L(5360, q, .00049)
        W((5380, q), (5400, q)); W((5400, q), (5400, q+10)); C('NLRES92', 5400, q+30, V, pts=list(zip(iv, v1)))
        W((5240, q+50), (5320, q+50), (5400, q+50), (5440, q+50))
    W((5440, 5410), (5440, 5310), (5440, 5210), (5440, 5200), (5640, 5200))
    # ---- trafo ----
    C('RLC3', 5320, y, 0, {k: v for i in range(3) for k, v in ((3*i, 80.), (3*i+1, .033), (3*i+2, .4e-3))}, rot='Trafo')
    W((5340, y), (5480, y), (5620, y), f=3)
    W((5480, y), (5480, 5080), (5500, 5080), f=3); C('SPLITTER', 5520, 5080)
    for k, q in enumerate((5060, 5100, 5140)):
        W((5540, 5070 + 10*k), (5600, q)); C('RLC', 5620, q, 0, {0: 5.5, 1: .017, 2: 0.})
    W((5640, 5060), (5640, 5100), (5640, 5140), (5640, 5200), (5640, 5210)); R(5640, 5230, c['r_trafo'], V, terra=[1])
    # ---- BT e quadro ----
    lcc(d, 5640, y, 'lv', c['L_lv'], 'BT1'); W((5660, y), (5740, y), f=3); C('SPLITTER', 5760, y)
    W((5780, 4990), (5820, 4900), (6220, 4900)); W((5780, 5000), (5840, 5000), (5960, 5000), (6220, 5000)); W((5780, 5010), (5860, 5040))
    W((5960, 5000), (5960, 5010)); C('RLC', 5960, 5030, V, {0: 100., 1: 100., 2: 0.}); W((5960, 5050), (5960, 5060))
    C('RLC', 5960, 5080, V, {0: 10., 1: 1., 2: 0.}); W((5960, 5100), (5860, 5100), (5860, 5040))
    C('PROBE_V', 5820, 4860); W((5820, 4880), (5820, 4900))
    for q, r in ((4900, 'Fase A'), (5000, 'Fase B')):
        C('LINEZT_1', 6240, q, 0, {0: .007, 1: 500., 2: 2.9e8, 3: c['l_int'], 4: 1., 5: 0.}  , rot=r)
    W((6260, 4900), (6320, 4900), (6420, 4900)); W((6260, 5000), (6340, 5000))
    C('PROBE_V', 6320, 4860); W((6320, 4880), (6320, 4900))

    pe = c['r_casa'] > 0; g = [] if pe else [1]
    def dps(x, q, xt, yt):
        """DPS IEEE adaptado; (xt, yt) = ponto da fase. Entrada em x."""
        p = M.SPD; a0, a1 = S.points('fitted', p); ld = p['LD'] + c['lead']
        W((xt, yt), (xt, q), (x, q)); C('PROBE_I', x+20, q); W((x+40, q), (x+60, q))
        par(x+80, q, lambda a, b: L(a, b, ld*1e-3), lambda a, b: R(a, b, 14*ld*1e-6/p['dt'])); W((x+100, q), (x+120, q))
        par(x+140, q, lambda a, b: L(a, b, p['L0']*1e-3), lambda a, b: R(a, b, p['R0'])); W((x+160, q), (x+180, q), (x+220, q), (x+240, q))
        W((x+180, q), (x+180, q+10)); C('RLC', x+180, q+30, V, {0: .01, 1: 0., 2: p['C']*1e-3}, terra=g)
        W((x+220, q), (x+220, q+10)); C('NLRES92', x+220, q+30, V, pts=a0, terra=g)
        par(x+260, q, lambda a, b: L(a, b, p['L1']*1e-3), lambda a, b: R(a, b, p['R1'])); W((x+280, q), (x+300, q), (x+300, q+10))
        C('NLRES92', x+300, q+30, V, pts=a1, terra=g)
        if pe:
            W((x+180, q+50), (x+220, q+50), (x+300, q+50), (x+340, q+50))
    if c['entrada']:
        for q, t in ((5220, (5820, 4900)), (5330, (5840, 5000)), (5440, (5860, 5100))): dps(5880, q, *t)
        if pe: W((6220, 5270), (6220, 5380), (6220, 5490), (6220, 5520))
    if c['tomada']:
        for q, t in ((5220, (6320, 4900)), (5330, (6340, 5000))): dps(6360, q, *t)
        if pe: W((6700, 5270), (6700, 5380), (6700, 5520), (6220, 5520))
    if pe:
        W((6220, 5520), (6220, 5530)); R(6220, 5550, c['r_casa'], V, terra=[1], rot='Terra da casa')
    # ---- corpo humano ----
    pele = lambda x, q: par(x, q, lambda a, b: R(a, b, 1e4), lambda a, b: K(a, b, .25))
    pele(6440, 4900); W((6460, 4900), (6480, 4900)); R(6500, 4900, 200.); W((6520, 4900), (6560, 4900), (6600, 4900))
    W((6560, 4900), (6560, 4870)); R(6560, 4850, 200., V); W((6560, 4830), (6560, 4810), (6600, 4810)); W((6560, 4770), (6600, 4770))
    R(6560, 4790, 1e4, V); K(6600, 4790, 10., V)
    R(6620, 4900, 200.); W((6640, 4900), (6660, 4900)); pele(6680, 4900); W((6700, 4900), (6800, 4900), (6800, 4950)); K(6800, 4970, .088e-3, V)
    W((6560, 4900), (6560, 4930)); R(6560, 4950, 300., V, rot='Coracao'); W((6560, 4970), (6560, 4980)); C('PROBE_I', 6560, 5000, V)
    W((6560, 5020), (6560, 5040), (6580, 5040)); W((6560, 5040), (6560, 5110), (6580, 5110))
    for q in (5040, 5110):
        R(6600, q, 300.); W((6620, q), (6640, q)); pele(6660, q)
    W((6680, 5040), (6800, 5040), (6800, 4990)); W((6680, 5110), (6740, 5110), (6740, 5120))
    R(6740, 5140, c['r_pe'], V, terra=[] if c['equip'] else [1], rot='Pe-solo')
    if c['equip']: W((6740, 5160), (6740, 5520), (6700, 5520) if c['tomada'] else (6220, 5520))
    d.salva(dest)
    return d


if __name__ == '__main__':
    out = M.BASE / 'atpdraw'; D = dict(entrada=True); T = dict(tomada=True)
    for n, k in {'sem': {}, 'entrada': D, 'tomada': T, 'ambos': {**D, **T}}.items():
        monta(out / f'T0_{n}.acp', **k)
        if k:
            monta(out / f'T10_{n}.acp', r_casa=10., **k); monta(out / f'EQ10_{n}.acp', r_casa=10., equip=True, **k)
    print(P)
