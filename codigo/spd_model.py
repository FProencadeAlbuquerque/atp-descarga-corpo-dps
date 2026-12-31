"""Modelo IEEE WG 3.4.11 (Modelo 1 de Bayadi, 2008) adaptado a um DPS de 275 V.

Curva estatica medida: Hadjicostas et al. (2023), eq. (1) e Tabela III.
"""
import numpy as np
from atpio import rlc, r92

COEF = [0.238, 0.284, -1.770, 0.772, 38.240, 529.825]      # a5..a0, I em A
# Curvas originais do IEEE em pu de V10 (as mesmas pu usadas em Sistema2.acp)
I_IEEE = np.array([100., 1e3, 3e3, 1e4, 2e4])
A0_PU = np.array([0.974, 1.052, 1.108, 1.195, 1.277])
A1_PU = np.array([0.788, 0.866, 0.922, 1.009, 1.091])


def vr(i):
    return np.polyval(COEF, np.log10(i))


V10 = float(vr(1e4))
D_MOV, N = 2.0e-3, 1                      # espessura do disco [m], colunas


def formulas(d=D_MOV, n=N):
    """Formulas IEEE: L em uH, R em ohm, C em pF (d em m)."""
    return dict(L0=0.2 * d / n, R0=100 * d / n, L1=15 * d / n, R1=65 * d / n, C=100 * n / d)


def points(kind, par):
    """V-I de A0/A1. 'scaled' = curva AT x V10; 'fitted' = forma medida em BT."""
    if kind == 'scaled':
        k0, k1 = A0_PU * V10, A1_PU * V10
        lead = 0.81 * V10, 0.623 * V10
        i = np.r_[2e-6, I_IEEE]
        return list(zip(i, np.r_[lead[0], k0])), list(zip(i, np.r_[lead[1], k1]))
    i = np.array([1e-3, 1., 30., 100., 300., 1e3, 2e3, 5e3, 1e4, 2e4, 4e4])
    v = np.r_[430., 505., vr(i[2:])]      # U1mA tipico de MOV 275 V (430 V)
    a1 = v * par['k1']
    ratio = np.interp(np.log10(i), np.log10(I_IEEE), A0_PU / A1_PU)
    return list(zip(i, a1 * ratio)), list(zip(i, a1))


def cards(node, pre, par, kind='fitted', gnd='', lead=0.0):
    """Cartoes do DPS entre node e gnd. par: L em uH, C em nF; lead = L dos condutores [uH]."""
    a, b = f'{pre}A', f'{pre}B'
    A0, A1 = points(kind, par)
    out = ['$VINTAGE,1']
    top = node
    ls = par.get('LD', 0) + lead
    if ls:
        top = f'{pre}X'
        out += [rlc(node, top, l=ls * 1e-3), rlc(node, top, r=7 * 2 * ls * 1e-6 / par['dt'])]
    out += [rlc(top, a, l=par['L0'] * 1e-3), rlc(top, a, r=par['R0']),
            rlc(a, gnd, r=par.get('RS', .01), c=par['C'] * 1e-3),
            rlc(a, b, l=par['L1'] * 1e-3), rlc(a, b, r=par['R1']), '$VINTAGE,0']
    return out + r92(a, gnd, A0) + r92(b, gnd, A1)
