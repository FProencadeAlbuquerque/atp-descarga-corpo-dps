"""Tensao induzida por descarga proxima: campo TL (Rusck) + solo com perdas (Cooray-Rubinstein),
acoplamento de Agrawal resolvido por caracteristicas. O efeito do campo em cada trecho de linha vira
fonte de corrente J = Yc.F nas duas pontas do trecho, somada ao modelo JMarti do ATP."""
import numpy as np
from atpio import num
C0, MU, EPS = 2.998e8, 4e-7*np.pi, 8.854e-12
DT = 4e-8                                              # passo do calculo do campo


def canal(r, h, t, b):
    """Degrau de 1 A subindo a b*c. Devolve integral de dz'/R do trecho carregado visto de (r, h)."""
    ct = C0*t; a = 1 - 1/b**2; B = h - ct/b; d = h*h + r*r - ct*ct
    on = ct > np.hypot(r, h)
    z = np.where(on, (B + np.sqrt(np.maximum(B*B - a*d, 0)))/a, 0.)
    return np.where(on, np.arcsinh((z-h)/r) + np.arcsinh(h/r), 0.), z, on


def degrau(r, h, t, b):
    """phi(h), v_i(h) = -int Ez dz e Hphi(0) por ampere de degrau (solo perfeito, com imagem)."""
    phi = (canal(r, h, t, b)[0] - canal(r, -h, t, b)[0])/(4*np.pi*EPS*b*C0)
    _, z, on = canal(r, 0., t, b); R = np.hypot(r, z); q = 1/(b*C0) + z/(R*C0)
    va = np.where(on, h*MU/(2*np.pi)/(q*R), 0.)
    H = np.where(on, (z/r + r/(R*C0)/q)/R/(2*np.pi), 0.)
    return phi, phi + va, H


def corrente(t, ipk=30e3, a=11208.2, b=783386.4):
    tp = np.log(b/a)/(b-a); return ipk*(np.exp(-a*t)-np.exp(-b*t))/(np.exp(-a*tp)-np.exp(-b*tp))


def yc(hs, xs, r=.004, rho=100., f=1e5):
    """Admitancia de surto com retorno pelo solo (profundidade complexa de Deri) na frequencia f; rho=0: solo ideal."""
    hs, xs = np.array(hs), np.array(xs); D = xs[:, None]-xs[None]; m, p = hs[:, None]-hs[None], hs[:, None]+hs[None]
    np.fill_diagonal(m, r); d = np.hypot(D, m); P = np.log(np.hypot(D, p)/d); Z = P
    if rho: q = 1/np.sqrt(2j*np.pi*f*MU/rho); Z = np.log(np.sqrt(D**2 + (p+2*q)**2)/d)
    w, V = np.linalg.eig(Z @ P); return np.linalg.inv(np.abs(60*(V*np.sqrt(w)) @ np.linalg.inv(V)))


def fontes(xa, xb, hs, xs, x0, y0, i, t, b=.5, rho=100., er=10., dx=None):
    """F nas pontas a e b (condutor x tempo) para a corrente i(t); linha de xa a xb, raio em (x0, y0)."""
    dx = dx or max(2., (xb-xa)/200); n = len(t); N = 2*n; dt = t[1]; x = np.linspace(xa, xb, int(round((xb-xa)/dx))+1); X = x[:, None]
    s = 8/(N*dt) + 2j*np.pi*np.fft.rfftfreq(N, dt); w = np.exp(-s[0].real*np.arange(N)*dt)
    lap = lambda f: np.fft.rfft(f*w[:f.shape[-1]], N)*dt
    inv = lambda F: np.fft.irfft(F, N)[..., :n]/dt/w[:n]
    zc = np.array(xs); FA, FB = [], []; g = np.gradient(i, dt); g[0] /= 2; I = lap(g)
    for h, o in zip(hs, zc):
        r = np.hypot(X-x0, y0+o); ph, vi, H = degrau(r, h, t[None], b)
        ph, vi = inv(lap(ph)*I), inv(lap(vi)*I)
        E = -np.gradient(ph, x, axis=0)
        if rho: E = E - inv(lap(H)*I*np.sqrt(MU*s/(1/rho+s*EPS*er)))*(X-x0)/r
        at = lambda f, tau: np.interp(t-tau, t, f, left=0.)
        ga = np.array([at(e, (q-xa)/C0) for e, q in zip(E, x)]); gb = np.array([at(e, (xb-q)/C0) for e, q in zip(E, x)])
        T = (xb-xa)/C0
        FA.append(vi[0]-at(vi[-1], T)-np.trapezoid(ga, x, axis=0)); FB.append(vi[-1]-at(vi[0], T)+np.trapezoid(gb, x, axis=0))
    return np.array(FA), np.array(FB)


def cartoes(no, J, t, tol=.05):
    """J(t) linear por partes como soma de rampas tipo 12 (Douglas-Peucker)."""
    k = {0, len(t)-1}; P = [(0, len(t)-1)]
    while P:
        a, b = P.pop()
        if b-a < 2: continue
        e = np.abs(J[a:b+1]-np.interp(t[a:b+1], [t[a], t[b]], [J[a], J[b]])); m = e.argmax()
        if e[m] > tol: k.add(a+m); P += [(a, a+m), (a+m, b)]
    k = sorted(k); o = []
    for a, b in zip(k, k[1:]):
        if abs(J[b]-J[a]) > 1e-4: o.append(f"12{no:<6}-1{J[b]-J[a]:10.5f}{0.:10.1f}{num(t[b]-t[a], 10)}{0.:10.1f}{0.:10.1f}{num(t[a], 10) if a else '       0.0'}{1.:10.1f}")
    return o


if __name__ == '__main__':                             # validacao: linha longa, 1 condutor, solo perfeito, degrau
    t = np.arange(0, 12e-6, 2e-8)
    for b in (.3, .5):
        for y0 in (60., 100.):
            i = 30e3*np.minimum(t/4e-8, 1); h = 10.
            Fa, Fb = fontes(-1500, 0, [h], [0.], 0., y0, i, t, b=b, rho=0); Ga, Gb = fontes(0, 1500, [h], [0.], 0., y0, i, t, b=b, rho=0)
            v = ((Fb+Ga)/2)[0]                          # no x=0: duas linhas iguais, V = (E1+E2)/2
            ru = 30*30e3*h/y0*(1+b/np.sqrt(2)/np.sqrt(1-b*b/2)); print(f'b={b} y={y0:.0f} calculado {v[t<4.5e-6].max()/1e3:.1f} kV  Rusck {ru/1e3:.1f} kV')
