"""Figuras do artigo, em ingles e em cor (distintas tambem em cinza). Uso: figuras_en.py [nome ...]"""
import csv, json, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch, Ellipse
from matplotlib.colors import LinearSegmentedColormap as LSC
import modelo as M, spd_model as S, sistema
B = sistema.BASE; O = B/'artigo_ieee'/'figs'; O.mkdir(parents=True, exist_ok=True)
VM, AZ, VD, CZ, TX = '#D1495B', '#00798C', '#EDAE49', '#8D99A6', '#22303C'
plt.rcParams.update({'font.family': 'Times New Roman', 'mathtext.fontset': 'stix', 'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.edgecolor': '#55606B', 'axes.linewidth': .7, 'text.color': TX, 'axes.labelcolor': TX, 'xtick.color': TX, 'ytick.color': TX, 'axes.titlesize': 8.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'pdf.fonttype': 42})
def salva(f, n): f.savefig(O/f'{n}.pdf'); f.savefig(O/f'{n}.png', dpi=450); plt.close(f)
def corta(t, y, tm):                                   # so a janela exibida, com ate 4000 pontos
    k = np.flatnonzero(t <= tm*1.01); k = k[::max(1, len(k)//4000)]; return t[k], {q: v[k] for q, v in y.items()}
def grade(a, e='y'): a.grid(axis=e, color='.92', lw=.6); a.set_axisbelow(True)
W1, W2 = 3.4, 7.0
ND = dict(vf_qd=0, vf_tom=0); C = {**M.CASOS, 'S_semND': ND, 'E_semND': dict(piso='pe', **ND)}
EST = {'semND': ('No SPD', VM, '-', 1.8), 'entrada': ('SPD at entrance', AZ, '-', 1.8), 'ambos': ('Entrance + outlet', VD, (0, (4, 1.5)), 1.8)}

def fig_circuito():
    """Circuito equivalente por fase, com os valores de modelo.py (1 unidade = 0,05 pol)."""
    d = M.DEF; H = 85; f, a = plt.subplots(figsize=(W2, H/20)); f.subplots_adjust(0, 0, 1, 1); a.set(xlim=(0, 140), ylim=(0, H)); a.axis('off')
    RD, TL = VM, AZ
    def L(x, y, c=TX, w=1., z=3, **k): a.plot(x, y, color=c, lw=w, zorder=z, solid_capstyle='round', solid_joinstyle='round', **k)
    def T(x, y, s, **k): a.text(x, y, s, **{**dict(fontsize=7.5, ha='center', va='center', zorder=9), **k})
    def no(x, y, c=TX): a.add_patch(Circle((x, y), .55, fc=c, ec=c, zorder=6))
    def term(x, y, s, ha): a.add_patch(Circle((x, y), .8, fc='w', ec=TX, lw=1, zorder=6)); T(x+(1.6 if ha == 'left' else -1.6), y, s, ha=ha, weight='bold')
    def terra(x, y, c=TX):
        for i in range(3): L([x-1.8+.6*i, x+1.8-.6*i], [y-.8*i]*2, c, 1.1)
    # elemento entre (x,y0) e (x,y1) ou (x0,y) e (x1,y); corpo centrado, com fios ate as pontas
    def el(t, p, q, c=TX, n=5., fc='w'):
        p, q = np.array(p, float), np.array(q, float); D = np.hypot(*(q-p)); u = (q-p)/D; v = np.array([-u[1], u[0]]); m = (p+q)/2
        n = {'C': 1.2, 'G': 2.4}.get(t, n); A, Z = m-u*n/2, m+u*n/2; W = lambda P, **k: L(*np.array(P).T, c, **k)
        W([p, A]); W([Z, q])
        if t in 'RV':
            a.add_patch(Polygon([A+v*1.1, Z+v*1.1, Z-v*1.1, A-v*1.1], closed=True, fc=fc, ec=c, lw=1, zorder=4))
            if t == 'V': W([A-u*.3-v*2.1, A-u*.3-v*1.5, Z+u*.3+v*1.5, Z+u*.3+v*2.1], z=5)
        elif t == 'L':
            h = np.linspace(0, np.pi, 24); W(np.vstack([A+u*(n/4)*(k+.5-np.cos(h)[:, None]/2)-(v if u[1] else -v)*1.25*np.sin(h)[:, None] for k in range(4)]))
        elif t == 'C':
            for P in (A, Z): W([P-v*1.7, P+v*1.7], w=1.5)
        elif t == 'G':
            for P, g in ((A, 1), (Z, -1)): a.add_patch(Polygon([P-v*1.05-u*g*.5, P+v*1.05-u*g*.5, P+u*g*.95], closed=True, fc=c, ec=c, lw=.5, zorder=4))
    def linha(x0, x1, y, s, c='#E8EDF1'):                # linha de parametros distribuidos (1 ou 2 condutores)
        lo, hi = min(y)-1.9, max(y)+1.9; a.add_patch(FancyBboxPatch((x0, lo), x1-x0, hi-lo, boxstyle='round,pad=0,rounding_size=1', fc=c, ec=TX, lw=1, zorder=5))
        T((x0+x1)/2, (lo+hi)/2, s, fontsize=7.2)
    def dps(x, y1, y0, s):
        a.add_patch(Rectangle((x-3, (y0+y1)/2-4), 6, 8, fc='#E2F1F3', ec=TL, lw=.9, ls=(0, (3, 1.5)), zorder=2)); el('V', (x, y1), (x, y0), TL, 4.6); T(x-3.7, (y0+y1)/2, s, color=TL, weight='bold', ha='right')
    # ---- (a) rede MT e transformador
    yh, ye, yn = 74, 52.5, 61
    T(1, H-2.2, '(a) MV network and transformer', ha='left', weight='bold', fontsize=8.5)
    L([5, 10], [yh]*2); L([18, 102], [yh]*2); L([121, 133], [yh]*2); el('R', (5, yh), (5, ye)); terra(5, ye); T(6.8, 63.2, '450 Ω', ha='left')
    linha(10, 18, [yh], '1 km')
    x = 26; L([x, x], [yh, 65.6], RD); L([x, x], [60.8, ye], RD); a.add_patch(Circle((x, 63.2), 2.4, fc='#FBE9EC', ec=RD, lw=1.1, zorder=4)); a.annotate('', (x, 64.9), (x, 61.4), arrowprops=dict(arrowstyle='-|>', color=RD, lw=1, mutation_scale=7, shrinkA=0, shrinkB=0), zorder=6)
    terra(x, ye, RD); T(22.8, 64.4, '$i(t)$', ha='right', color=RD, fontsize=8.5); T(22.8, 61.4, f"{d['ipk']/1e3:.0f} kA", ha='right', color=RD)
    el('R', (32.5, yh), (32.5, ye), RD); terra(32.5, ye, RD); T(34.3, 63.2, '1 kΩ', ha='left', color=RD); no(26, yh); no(32.5, yh); T(29.2, 78, 'Direct stroke', color=RD, weight='bold')
    for k, x in enumerate((44, 62, 80)):
        no(x, yh); T(x, yh+2.6, f'P{k}', weight='bold'); el('G', (x, yh), (x, 65)); el('R', (x, 65), (x, ye), n=4.6); terra(x, ye); T(x+1.8, 58.8, f"{d['r_poste']:g} Ω", ha='left'); T(x+1.8, 69.5, f"{d['vf_mt']/1e3:.0f} kV", ha='left')
        linha(x+5, x+13, [yh], '50 m')
    no(97.5, yh); T(97.5, yh+2.6, 'MV', weight='bold'); el('V', (97.5, yh), (97.5, yn), n=4.6); T(94.7, 65.6, 'MV\narrester', ha='right', fontsize=7.2)
    a.add_patch(FancyBboxPatch((101.2, 58.6), 28.6, 21.6, boxstyle='round,pad=0,rounding_size=1.2', fc='#F5F7F9', ec=CZ, lw=.8, ls=(0, (4, 2)), zorder=1)); T(115.5, 82, 'Transformer, 45 kVA', fontsize=7.5)
    for t, x0, x1, s, n in (('R', 102, 108.6, '80 Ω', 4.6), ('L', 108.6, 115.6, '33 µH', 5), ('C', 115.6, 121, '0.4 nF', 5)):
        el(t, (x0, yh), (x1, yh), n=n); T((x0+x1)/2, yh+3, s, fontsize=7.2)
    no(125, yh); el('R', (125, yh), (125, 67.4), n=4.2); el('L', (125, 67.4), (125, yn), n=4.6); T(122.9, 70.8, '5.5 Ω', ha='right', fontsize=7.2); T(122.9, 64.4, '17 µH', ha='right', fontsize=7.2)
    L([97.5, 133], [yn]*2); no(125, yn); no(111, yn); el('R', (111, yn), (111, ye), n=4.6); terra(111, ye); T(112.8, 56.4, f"{d['r_trafo']:g} Ω", ha='left')
    term(133, yh, 'A', 'left'); term(133, yn, 'N', 'left')
    # ---- (b) rede BT, instalacao e corpo
    yh, yp, yb = 38, 20, 9.5
    T(1, 46.2, '(b) LV line, installation and human body', ha='left', weight='bold', fontsize=8.5)
    a.add_patch(FancyBboxPatch((87.6, 11.2), 51.4, 33.8, boxstyle='round,pad=0,rounding_size=1.2', fc='#FDF3F4', ec='none', zorder=0)); T(137.6, 43, 'Human body', ha='right', color=RD, weight='bold')
    term(5, yh, 'A', 'right'); term(5, yp, 'N', 'right'); L([5.8, 81], [yh]*2); L([5.8, 81], [yp]*2); linha(9, 17, [yh, yp], 'LV line\n100 m')
    no(24, yh); el('R', (24, yh), (24, 29.5), n=4.4); el('L', (24, 29.5), (24, yp), n=5); no(24, yp); T(25.8, 33.7, '100 Ω', ha='left'); T(25.8, 24.8, '100 mH', ha='left')
    T(24, yh+2.6, 'Panel', weight='bold'); T(20.7, yp+1.8, 'PE', weight='bold')
    no(20.7, yp); el('R', (20.7, yp), (20.7, 7), n=5); terra(20.7, 7); T(18.9, 13.5, f"{d['r_casa']:g} Ω", ha='right')
    no(41, yh); no(41, yp); dps(41, yh, yp, 'SPD 1'); no(48, yh); no(48, yp); el('G', (48, yh), (48, yp)); T(49.7, 29, f"{d['vf_qd']/1e3:.0f} kV", ha='left')
    linha(56, 64, [yh, yp], 'Wiring\n20 m'); no(75, yh); no(75, yp); dps(75, yh, yp, 'SPD 2'); no(81, yh); el('G', (81, yh), (81, yp)); T(82.6, 29, f"{d['vf_tom']/1e3:.0f} kV", ha='left')
    T(81, yh+2.6, 'Outlet', weight='bold')
    def pele(p, q):                            # 10 kohm || 0,25 uF || ruptura
        p, q = np.array(p, float), np.array(q, float); u = (q-p)/np.hypot(*(q-p)); v = np.array([-u[1], u[0]]); A, Z = p+u*1.1, q-u*1.1; L(*np.array([p, A]).T, RD); L(*np.array([Z, q]).T, RD)
        for k, t in ((3.4, 'R'), (0, 'C'), (-3.4, 'G')): el(t, A+v*k, Z+v*k, RD, 4)
        for P in (A, Z): L(*np.array([P+v*3.4, P-v*3.4]).T, RD)
    L([81, 88.6], [yh]*2, RD); pele((88.6, yh), (97.4, yh)); T(93, 31.6, 'hand skin', color=RD, fontsize=7.2)
    el('R', (97.4, yh), (106, yh), RD); T(101.5, yh+2.9, '200 Ω', color=RD); T(101.5, yh-2.7, 'arm', color=RD, fontsize=7.2)
    el('R', (106, yh), (117.5, yh), RD, 6, '#F3B8C0'); T(111, yh+2.9, '300 Ω', color=RD); T(111, yh-2.7, 'chest', color=RD, fontsize=7.2)
    a.annotate('', (119.8, yh), (116.6, yh), arrowprops=dict(arrowstyle='-|>', color=RD, lw=1.1, mutation_scale=8, shrinkA=0, shrinkB=0), zorder=7); T(118.6, yh+2.7, '$i_b$', color=RD, fontsize=9)
    L([117.5, 132], [yh]*2, RD)
    for x in (119.8, 132): el('R', (x, yh), (x, 29.8), RD, 4.4); pele((x, 29.8), (x, 21.4)); el('R', (x, 21.4), (x, 13.2), RD, 4.4)
    L([111, 132], [13.2]*2, RD); no(119.8, 13.2, RD); no(119.8, yh, RD)
    T(125.9, 33.9, '300 Ω\nper leg', color=RD, fontsize=7.2); T(111.8, 25.6, 'foot\nskin', color=RD, fontsize=7.2); T(125.9, 17.3, f"{d['r_pe']:.0f} Ω\nper foot", color=RD, fontsize=7.2)
    # retorno: piso ligado ao PE da entrada ou terra remota
    GR = '#3A7D44'; L([28, 28, 100], [yp, yb, yb], GR, 1.2); no(28, yp); term_ = lambda x, y, c: a.add_patch(Circle((x, y), .7, fc='w', ec=c, lw=1, zorder=6))
    L([111, 111], [13.2, 7], RD); L([111, 101.4], [7, 9.1], RD, 1.4); term_(111, 7, RD); term_(101, yb, GR); term_(101, 4.2, TX); L([100.3, 95], [4.2]*2); L([95, 95], [4.2, 3.2]); terra(95, 3.2)
    T(64, yb+1.8, 'bonded floor (return through PE)', color=GR); T(92.2, 3, 'remote earth', ha='right')
    T(97.6, 21.5, 'Each skin element:\n10 kΩ || 0.25 µF,\nbreakdown at 1 kV', color=RD, fontsize=7.2)
    salva(f, 'fig_circuito')

def fig_ilustracao():
    """Ilustracao do sistema (fora do artigo; util em slides)."""
    f, a = plt.subplots(figsize=(W2, 3.35)); f.subplots_adjust(0, 0, 1, 1); a.set(xlim=(0, 140), ylim=(0, 67)); a.axis('off')
    a.imshow(np.linspace(0, 1, 200)[:, None], extent=(0, 140, 14, 67), aspect='auto', cmap=LSC.from_list('c', ['#FFFFFF', '#F3F7FA', '#C5D3DF']), origin='lower', zorder=0)
    a.add_patch(Rectangle((0, 0), 140, 14, fc='#E9DFD0', ec='none', zorder=0)); a.plot([0, 140], [14, 14], color='#A8977C', lw=1)
    L = lambda x, y, c=TX, w=1.1, z=4, **k: a.plot(x, y, color=c, lw=w, zorder=z, solid_capstyle='round', **k)
    T = lambda x, y, s, **k: a.text(x, y, s, **{**dict(fontsize=7.2, ha='center', va='center', zorder=9), **k})
    FA, NE = '#B5542B', '#3A7D44'
    def nuvem(x, y, k, c):
        for dx, dy, r in ((-6, 0, 3.4), (-2.4, 1.8, 4.2), (2.4, 1.4, 4), (6, -.2, 3.2), (0, -1, 3.6)): a.add_patch(Ellipse((x+k*dx, y+k*dy), 2.1*k*r, 1.75*k*r, fc=c, ec='none', zorder=3))
    nuvem(20, 59.5, 1., '#6C7A89'); nuvem(22.5, 60.5, .7, '#8794A1'); nuvem(74, 60, .85, '#8794A1'); nuvem(76, 60.8, .6, '#A3AEB9')
    def raio(p, c, z=6, ec='#8A5A00', al=1): a.add_patch(Polygon(p, closed=True, fc=c, ec=ec, lw=.7, zorder=z, alpha=al, joinstyle='round'))
    raio([(16, 55.5), (12.2, 49.2), (14.4, 49.4), (10.6, 42.2), (17.6, 51), (15.3, 50.7), (19, 55.5)], '#FFC93C')
    raio([(74, 56), (71.6, 41), (73.6, 41.3), (70.6, 14.2), (76.9, 43.8), (74.7, 43.4), (77, 56)], '#FFF1C4', ec='#B08B3A', z=2)
    T(5.6, 53, 'Direct\nstroke', weight='bold', fontsize=7.6); T(60, 53, 'Nearby stroke\n(60 m from the line)', weight='bold', fontsize=7.6)
    def terra(x, s):
        L([x, x], [14, 8.4], NE, 1.3)
        for i in range(3): L([x-1.7+.55*i, x+1.7-.55*i], [8.4-.9*i]*2, NE, 1.3)
        T(x, 4, s, fontsize=7.2)
    def poste(x, h=40):
        a.add_patch(Rectangle((x-.55, 14), 1.1, h-14, fc='#9C8B75', ec='#6E604E', lw=.5, zorder=3)); a.add_patch(Rectangle((x-3.4, h-3), 6.8, 1, fc='#7D6D59', ec='none', zorder=3))
        for d in (-2.8, 0, 2.8): a.add_patch(Rectangle((x+d-.4, h-2), .8, 1.7, fc='#C9D3DB', ec='#5E6A75', lw=.4, zorder=5))
    px = (10, 26, 42, 58)
    for x in px: poste(x)
    for d in (-2.8, 0, 2.8):
        for x0, x1 in ((-8, 10), *zip(px, px[1:])):
            t = np.linspace(0, 1, 30); L(x0+d+(x1-x0)*t, 39.8-6*t*(1-t), '#3F4A54', .8)
    for x, s in zip(px[:3], ('P0', 'P1', 'P2')): T(x+2.4, 32, s); terra(x, '23.7 Ω')
    T(34, 42.6, 'MV line, 3 × 50 m', fontsize=7.4)
    a.add_patch(FancyBboxPatch((59.3, 25.4), 6, 8, boxstyle='round,pad=.1,rounding_size=.9', fc='#AEBBC6', ec=TX, lw=.9, zorder=6)); T(62.3, 29.4, '45\nkVA', fontsize=6.8)
    L([58, 60.6, 60.6], [37, 37, 33.5]); terra(58, '15 Ω'); T(52.3, 29.4, 'Transformer', fontsize=7.2)
    L([62.3, 62.3, 58.7], [25.4, 20, 20], NE, 1.3)
    # casa em corte
    hx0, hx1 = 88, 134
    a.add_patch(Rectangle((hx0, 14), hx1-hx0, 28, fc='#FFFDF8', ec=TX, lw=1.4, zorder=1)); a.add_patch(Polygon([(hx0-3, 42), (111, 55), (hx1+3, 42)], fc='#B9634A', ec=TX, lw=1.1, zorder=2)); a.add_patch(Rectangle((hx0, 13.1), hx1-hx0, 1.6, fc='#B9A88D', ec=TX, lw=.7, zorder=3))
    L([65.4, 91], [31.6, 37], FA, 1.3); L([65.4, 91], [27.4, 34.4], NE, 1.3); T(80.2, 37, 'LV line, 100 m', rotation=7, fontsize=7.4)
    a.add_patch(FancyBboxPatch((91, 27), 6.6, 12, boxstyle='round,pad=.1,rounding_size=.6', fc='#DDE4EA', ec=TX, lw=1, zorder=5)); T(94.3, 40.6, 'Panel', fontsize=7.2)
    def spd(x, y, n): a.add_patch(FancyBboxPatch((x-2.1, y-2), 4.2, 4, boxstyle='round,pad=.05,rounding_size=.6', fc=AZ, ec='white', lw=.8, zorder=8)); T(x, y, f'SPD\n{n}', color='white', weight='bold', fontsize=5.9, linespacing=.85)
    L([97.6, 116.5], [37, 37], FA, 1.5); L([116.5, 116.5], [37, 30.4], FA, 1.5); L([97.6, 113.2], [34.4, 34.4], NE, 1.5); L([113.2, 113.2], [34.4, 30.4], NE, 1.5)
    spd(94.3, 33, 1); T(108.6, 38.7, 'Wiring, 20 m (phase, PE)', fontsize=7.2)
    a.add_patch(FancyBboxPatch((112, 26.4), 5.8, 4.4, boxstyle='round,pad=.05,rounding_size=.6', fc='white', ec=TX, lw=1, zorder=6))
    for x in (113.4, 116.4): a.add_patch(Circle((x, 28.6), .55, fc=TX, zorder=7))
    T(114.9, 24.8, 'Outlet', fontsize=7.2); spd(109.2, 28.6, 2); L([111.3, 112], [28.6, 28.6])
    L([94.3, 94.3], [27, 14], NE, 1.3); terra(94.3, '10 Ω')
    # pessoa
    P, K = '#33475B', dict(solid_joinstyle='round')
    a.add_patch(Circle((126, 35.4), 2.15, fc=P, zorder=6)); L([126, 126], [31.4, 24.4], P, 9, 6); L([125.6, 121.4, 117.4], [31.6, 29.4, 28.8], P, 4, 6, **K); L([126.6, 129, 128.8], [31.4, 28, 24.6], P, 4, 6, **K)
    for s in (-1, 1): L([126+.7*s, 126+1.5*s, 126+1.6*s], [24.4, 19.6, 15.6], P, 4.6, 6, **K)
    L([117.2, 121.4, 125.9, 126, 124.7, 124.45], [28.8, 29.5, 31.6, 24.4, 19.6, 15.6], '#FF5A5F', 1.7, 10); L([126, 127.3, 127.55], [24.4, 19.6, 15.6], '#FF5A5F', 1.7, 10)
    for x in (124.45, 127.55): a.annotate('', (x, 14.4), (x, 17.6), arrowprops=dict(arrowstyle='-|>', color='#FF5A5F', lw=1.4, shrinkA=0, shrinkB=0), zorder=11)
    T(120.6, 33.6, 'Body\ncurrent', color='#C4323B', weight='bold', fontsize=7.2)
    L([94.3, 122.5], [11.6, 11.6], NE, 1.3, ls=(0, (4, 2))); L([122.5, 122.5], [11.6, 13.4], NE, 1.3); T(108.4, 9.4, 'floor bonded to PE', color=NE, fontsize=7.2)
    L([128.6, 128.6], [13.4, 8.4], '#7A6A52', 1.3, ls=(0, (2, 1.5)))
    for i in range(3): L([126.9+.55*i, 130.3-.55*i], [8.4-.9*i]*2, '#7A6A52', 1.3)
    T(128.6, 4, 'or remote earth', fontsize=7.2, color='#5F523F')
    L([69, 73], [9.8, 9.8], FA, 1.6); T(74, 9.8, 'phase', ha='left'); L([69, 73], [6.8, 6.8], NE, 1.6); T(74, 6.8, 'neutral / PE', ha='left')
    salva(f, 'fig_ilustracao')

def fig_dps():
    f = plt.figure(figsize=(W2, 2.35)); a = f.add_axes([.005, .02, .555, .9]); a.set(xlim=(0, 74), ylim=(-3.5, 34)); a.axis('off')
    f.text(.012, .945, '(a) IEEE arrester model adapted to a low-voltage SPD', weight='bold', fontsize=8.5, va='center')
    L = lambda x, y, c=TX: a.plot(x, y, color=c, lw=1.2, solid_capstyle='round')
    def bob(x, y, w, s, c=TX): t = np.linspace(0, 4*np.pi, 160); a.plot(x+w*t/(4*np.pi), y+1.7*np.abs(np.sin(t)), color=c, lw=1.4); a.text(x+w/2, y+2.5, s, ha='center', va='bottom', color=c, fontsize=8.5)
    def par(x, y, l, r, c=TX):
        bob(x+1, y+3, 8, l, c); L([x, x+1], [y+3]*2); L([x+9, x+10], [y+3]*2); L([x, x], [y-3, y+3]); L([x+10]*2, [y-3, y+3]); L([x, x+1.5], [y-3]*2); L([x+8.5, x+10], [y-3]*2)
        a.add_patch(Rectangle((x+1.5, y-4.2), 7, 2.4, fc='white', ec=TX, lw=1.1)); a.text(x+5, y-4.9, r, ha='center', va='top', fontsize=8.5)
    def nl(x, s): L([x, x], [22, 15]); L([x, x], [7, 2]); a.add_patch(Rectangle((x-1.7, 7), 3.4, 8, fc='#DCEFF1', ec=AZ, lw=1.4)); a.plot([x-3, x-1.6, x+3], [7.6, 7.6, 14.6], color=AZ, lw=1.4); a.text(x+3.7, 9.8, s, va='center', color=AZ, fontsize=9)
    L([2, 5], [22, 22]); bob(5, 22, 9, '$L_D$', AZ); L([14, 18], [22, 22]); par(18, 22, '$L_0$', '$R_0$'); L([28, 47], [22, 22])
    L([33, 33], [22, 12.6]); [a.plot([30.6, 35.4], [y, y], color=AZ, lw=1.8) for y in (12.6, 11)]; L([33, 33], [11, 2]); a.text(29.6, 11.8, '$C$', ha='right', va='center', color=AZ, fontsize=9)
    nl(42, '$A_0$'); par(47, 22, '$L_1$', '$R_1$', AZ); L([57, 64], [22, 22]); nl(64, '$A_1$'); L([2, 64], [2, 2])
    for y, s in ((22, 'Phase'), (2, 'PE')): a.plot(2, y, 'o', color=TX, ms=4); a.text(1.2, y+2, s, fontsize=8)
    a.plot([3, 6], [-2, -2], color=AZ, lw=2.6); a.text(7, -2, 'identified from low-voltage SPD tests', va='center', fontsize=7.6, color=AZ); a.plot([42, 45], [-2, -2], color=TX, lw=1.6); a.text(46, -2, 'IEEE formulas', va='center', fontsize=7.6)
    b = f.add_axes([.655, .185, .335, .70]); par_ = json.load(open(B/'resultados'/'dps_ajuste.json'))['par']; b.set_title('(b) Voltage–current curves')
    f0, f1 = S.points('fitted', par_); s0, s1 = S.points('scaled', par_); ok = lambda p: np.array([q for q in p if q[0] >= 90]).T
    for q, c, ls, l in ((s0, CZ, (0, (4, 1.5)), 'HV curve, scaled'), (s1, CZ, (0, (4, 1.5)), None), (f0, AZ, '-', 'Low-voltage SPD'), (f1, AZ, '-', None)): x, y = ok(q); m = x <= 2e4; b.semilogx(x[m], y[m], color=c, ls=ls, lw=1.8, label=l)
    y0, y1 = ok(f0)[1], ok(f1)[1]; b.text(2.3e4, np.interp(2e4, ok(f0)[0], y0), '$A_0$', color=AZ, va='center'); b.text(2.3e4, np.interp(2e4, ok(f1)[0], y1)-6, '$A_1$', color=AZ, va='center')
    b.set(xlabel='Current (A)', ylabel='Voltage (V)', xlim=(90, 3.6e4)); grade(b); b.legend(frameon=False, fontsize=7.5, loc='upper left', handlelength=2.2); salva(f, 'fig_dps')

def fig_modelos():
    import compara_modelos as K
    f, a = plt.subplots(figsize=(W1, 2.35), layout='constrained')
    for fn, l, c, ls, lw in ((K.resistivo, 'Nonlinear resistor', CZ, (0, (1.2, 1)), 1.5), (K.at, 'IEEE, HV curve and formulas', VD, (0, (4, 1.5)), 1.5), (K.orig, 'IEEE, adapted to LV', AZ, '-', 1.8)):
        S.cards = fn; t, y = M.solve('G_mod', **C['E_entrada']); S.cards = K.orig; v = (y['TOMA']-y['PET'])/1e3; k = t <= 6e-6; print(l, np.abs(v).max(), t[np.abs(v).argmax()]*1e6)
        a.plot(t[k]*1e6, v[k], color=c, ls=ls, lw=lw, label=l)
    a.set(xlabel='Time (µs)', ylabel='Phase-to-PE voltage at outlet (kV)', xlim=(0, 6), ylim=(-3.3, 5.6)); a.yaxis.label.set_size(7.6); grade(a); a.legend(frameon=False, fontsize=7.4, loc='upper left', handlelength=2.6); salva(f, 'fig_modelos')

def fig_corrente():
    f, ax = plt.subplots(2, 1, figsize=(W1, 3.7), layout='constrained', sharex=True)
    for a, p, t0 in zip(ax, 'SE', ('(a) Remote earth: SPDs have little effect', '(b) Bonded floor: charge drops by 82%')):
        for k, (l, c, s, lw) in EST.items():
            x, y = corta(*M.solve(f'G_{p}{k}', **C[f'{p}_{k}']), 3e-4); a.plot(x*1e6, y['i:CORAC'], color=c, ls=s, lw=lw, label=l)
            if k == 'semND' or (p == 'E' and k == 'ambos'): a.fill_between(x*1e6, 0, y['i:CORAC'], color=c, alpha=.16 if k == 'semND' else .5, lw=0)
        a.set(ylabel='Chest current (A)', xlim=(0, 300)); a.set_title(t0); a.axhline(0, color='#55606B', lw=.6); grade(a)
    ax[1].set_xlabel('Time (µs)'); ax[0].legend(frameon=False, fontsize=7.6)
    ax[1].annotate('about 1 A with SPDs', (150, -1), (165, 13), fontsize=7.6, arrowprops=dict(arrowstyle='-', color='#55606B', lw=.7)); salva(f, 'fig_corrente')

def fig_tensao():
    f, a = plt.subplots(figsize=(W1, 2.2), layout='constrained')
    for k in ('entrada', 'ambos'):
        l, c, s, lw = EST[k]; x, y = corta(*M.solve(f'G_E{k}', **C['E_'+k]), 1e-5); v = (y['TOMA']-y['PET'])/1e3; a.plot(x*1e6, v, color=c, ls='-', lw=1.5 if k == 'entrada' else 1.9, label=l)
        if k == 'entrada': a.fill_between(x*1e6, 0, v, color=c, alpha=.13, lw=0)
    a.annotate('', (3.0, 3.05), (3.4, 3.05), arrowprops=dict(arrowstyle='<->', lw=.8, color=TX, shrinkA=0, shrinkB=0)); a.text(3.55, 3.05, '0.4 µs: quarter-wave resonance, 20 m', fontsize=7.4, va='center')
    a.set(xlabel='Time (µs)', ylabel='Phase-to-PE voltage (kV)', xlim=(0, 10), ylim=(-3.6, 3.5)); grade(a); a.legend(frameon=False, fontsize=7.4, ncol=2, loc='lower right'); salva(f, 'fig_tensao')

def tab():
    return {x['caso']: float(x['I2t_A2s']) for x in csv.DictReader(open(B/'resultados'/'tabela_caso.csv', encoding='utf-8-sig'), delimiter=';')}

def fig_aterramento():
    r = tab(); R = [1, 2, 5, 10, 20, 50]; f, a = plt.subplots(figsize=(W1, 2.6), layout='constrained'); Y = {k: [r[f'R{q}{k}'] for q in R] for k in ('S_semND', 'S_ambos', 'E_semND', 'E_ambos')}
    a.axhspan(.116**2, 5, color=VM, alpha=.08, lw=0); a.axhline(.116**2, color=VM, lw=.9, ls=(0, (2, 1.5))); a.text(52, .116**2*1.2, 'IEEE Std 80 (50 kg)', fontsize=7.2, color='#A93546', ha='right')
    for k, l, c, s, m in (('S_semND', 'Remote, no SPD', VM, '-', 'o'), ('S_ambos', 'Remote, two SPDs', VM, (0, (4, 1.5)), 's'), ('E_semND', 'Bonded, no SPD', AZ, '-', 'o'), ('E_ambos', 'Bonded, two SPDs', AZ, (0, (4, 1.5)), 's')):
        a.loglog(R, Y[k], color=c, ls=s, marker=m, ms=4.6, mec='white', mew=.6, lw=1.6, label=l)
    a.set(xlabel='House grounding resistance (Ω)', ylabel='Specific energy, $\\int i^2\\,dt$ (A²s)', ylim=(5e-5, 3)); a.set_xticks(R, R); a.minorticks_off(); grade(a)
    f.legend(*a.get_legend_handles_labels(), loc='outside upper center', ncol=2, frameon=False, fontsize=7.5, columnspacing=1.2, handlelength=2.6); salva(f, 'fig_aterramento')

def fig_induzida():
    import induzida_atp as A
    f, ax = plt.subplots(2, 1, figsize=(W1, 3.5), layout='constrained', sharex=True)
    for k, (l, c, s, lw) in EST.items():
        t, y = corta(*A.solve(f'IF_{k}', {}, **A.CASOS[f'E_{k}']), 2e-5)
        for a, v in zip(ax, ((y['TOMA']-y['PET'])/1e3, y['i:CORAC'])):
            a.plot(t*1e6, v, color=c, ls=s, lw=lw, label=l)
            if k == 'semND': a.fill_between(t*1e6, 0, v, color=c, alpha=.16, lw=0)
    for a, t0, yl in zip(ax, ('(a) Outlet voltage', '(b) Chest current'), ('Phase-to-PE voltage (kV)', 'Chest current (A)')): a.set_title(t0); a.set(ylabel=yl, xlim=(0, 20)); a.axhline(0, color='#55606B', lw=.6); grade(a)
    ax[1].set_xlabel('Time (µs)'); ax[0].legend(frameon=False, fontsize=7.6); salva(f, 'fig_induzida')

def fig_mapa():
    r = tab(); J = json.load(open(B/'resultados'/'induzida.json')); ref = .116**2
    f, ax = plt.subplots(1, 2, figsize=(W2, 2.3), layout='constrained', sharey=True); K = (('semND', 'No SPD', 'o', 58), ('entrada', 'SPD at entrance', 'D', 40), ('ambos', 'Entrance + outlet', 's', 42))
    linhas = (('Direct stroke\nremote earth', 'S', 0), ('Direct stroke\nbonded floor', 'E', 0), ('Nearby stroke\nremote earth', 'S', 1), ('Nearby stroke\nbonded floor', 'E', 1))
    q = {x['caso']: x for x in csv.DictReader(open(B/'resultados'/'tabela_caso.csv', encoding='utf-8-sig'), delimiter=';')}; kq = [z for z in q['S_semND'] if z.startswith('Q')][0]
    for a, tt, xl in zip(ax, ('(a) Specific energy in the chest', '(b) Charge through the chest'), ('$\\int i^2\\,dt$ (A²s)', 'Charge (µC)')):
        for i, (l, p, ind) in enumerate(linhas):
            y = 3-i
            v = [(J[f'base|{p}_{k}']['I2t'] if ind else r[f'{p}_{k}']) if a is ax[0] else (J[f'base|{p}_{k}']['Q']*1e6 if ind else float(q[f'{p}_{k}'][kq])) for k, *_ in K]
            a.plot([min(v), max(v)], [y, y], color='#CBD3DA', lw=5, solid_capstyle='round', zorder=1)
            for (k, n, m, s), x in zip(K, v): a.scatter(x, y+{'semND': 0, 'entrada': .13, 'ambos': -.13}[k], s=s, marker=m, color=EST[k][1], ec='white', lw=.8, zorder=3+(k == 'entrada'), label=n if i == 0 else None)
            g = max(v)/min(v); a.text(max(v)*1.9, y, f'÷ {g:.0f}' if g >= 9.5 else (f'÷ {g:.1f}' if g > 1.1 else 'little change'), va='center', fontsize=8, weight='bold', color=AZ if g > 1.1 else '#A93546')
        a.set_xscale('log'); a.set_xlabel(xl); a.set_title(tt); grade(a, 'x'); a.set_yticks([3, 2, 1, 0], [z[0] for z in linhas]); a.set_ylim(-.6, 3.6); a.tick_params(axis='y', length=0); a.spines['left'].set_visible(False)
    ax[0].axvline(ref, color=VM, lw=1, ls=(0, (2, 1.5))); ax[0].text(ref*1.12, -.52, 'IEEE Std 80', fontsize=7.2, color='#A93546')
    h, l = ax[0].get_legend_handles_labels(); f.legend(h, l, loc='outside upper center', ncol=3, frameon=False, fontsize=8); salva(f, 'fig_mapa')

if __name__ == '__main__':
    for n in sys.argv[1:] or ('circuito', 'dps', 'modelos', 'corrente', 'tensao', 'aterramento', 'induzida', 'mapa'): globals()['fig_'+n]()
