# Descarga, corpo humano e DPS com modelo IEEE

**Caso principal:** `S_*` (pessoa em terra remota) e `E_*` (piso equipotencializado), sufixos `semND` (sem DPS e sem disrupção em BT), `sem`, `entrada`, `tomada` e `ambos`. Resultados em `resultados/tabela_caso.csv`. Hipóteses em `codigo/modelo.py`; `resultados_caso.py` refaz tudo (tabelas e figuras vão para `latex/`, criada ao rodar), `desenha_caso.py` recria os `.acp` e `confere_caso.py` compara com o que o ATPDraw rodou.

Comparação dos três modelos de DPS: `codigo/compara_modelos.py`. Figuras: `codigo/figuras_en.py` (saída em `artigo_ieee/figs/`, criada ao rodar).

**Tensão induzida** (raio a 60 m da rede): `atp/induzida/I<caso>.atp`, e `IR<caso>.atp` com a elevação do potencial do solo; resultados em `resultados/tabela_induzida.csv`. O campo é calculado em `codigo/induzida.py` e entra no ATP como fontes de corrente (cerca de 900, o limite da instalação). Rodar `campo_pre.py` e depois `resultados_induzida.py`; `induzida_atp.py` faz a validação. Os desenhos estão em `atpdraw/induzida/` (gerados por `desenha_caso.py`): as fontes entram como texto no componente Additional, ligadas aos nós `FIM`, `P0`, `P1`, `P2`, `MT`, `BT` e `QD`, que não podem ser renomeados. Rodados no ATPDraw, conferem com os decks em até 0,05% (`confere_induzida.py`); só o pico de `IS_sem` e `IRS_sem` difere, por ser uma espícula no instante da disrupção (carga igual em 0,4%).

Os casos `T0_*`, `T10_*` e `EQ10_*` abaixo seguem o circuito do artigo e ficam só como histórico.

Rodar no ATPDraw: abrir um caso em `atpdraw/` e teclar F2 (saída em `C:\EMTP\atpdraw\results`). Os `.atp` equivalentes, com carga e energia calculadas em TACS, estão em `atp/`. Pelo Python: `ajuste_dps.py`, depois `rodar_tudo.py`; `desenha.py` recria os `.acp` (apaga edições feitas neles à mão) e `compara_atpdraw.py` confere os dois.

Correção de 31/12/2026: até essa data a fiação interna era lida pelo ATP como 5 ohm em vez de 500 ohm (faltava o ponto decimal no cartão). Também a capacitância do DPS entrava como 4,5 pF em vez de 4,5 nF nos `.atp` feitos por código (os desenhos usavam o valor certo). Tudo foi refeito; os `.acp` dos casos do artigo foram regravados com o novo ajuste, mas não rodados de novo no ATPDraw.

| Arquivo | Caso |
|---|---|
| `T0_*` | DPS ligado a terra ideal (0 ohm), como no artigo |
| `T10_*` | DPS no aterramento da casa, 10 ohm; pessoa em terra remota |
| `EQ10_*` | igual, com o piso ligado ao PE (equipotencializado) |
| `*_sem`, `*_entrada`, `*_tomada`, `*_ambos` | posição do DPS |

Saídas no PlotXY (TACS, só nos arquivos de `atp/`): `QCORPO` = integral de i [C]; `QABS` = integral de |i| [C]; `ECORAC` = energia no resistor de 300 ohm [J]. Corrente no coração: chave CORAC-QUADR.

## Do artigo (Fig. 10 de Souza et al., 2025)
Surto 32,37 kA / -11208,2 / -783386,4 na fase C (30 kA), canal de 1 kohm, trafo RLC 80 ohm-33 uH-0,4 nF e RL 5,5 ohm-17 uH, neutro 15 ohm, fiação interna de 50 m e 500 ohm, cargas RL, corpo completo com 250 nF (a Fig. 3 traz 250 uF).

## Hipóteses minhas (o artigo não informa)
- MT 1 km + 1 km, BT 100 m, solo 100 ohm.m, geometrias em `sistema.py`; fim da MT casado com 450 ohm por fase.
- Para-raios de MT: o de `Sistema2.acp` (V10 = 46,2 kV), ligado à mesma terra de 15 ohm do neutro.
- Sem disrupção de isoladores nem da instalação BT.

## DPS: modelo IEEE completo (L0//R0, C, A0, L1//R1, A1)
d = 2 mm, 1 coluna: L0 = 0,4 nH, R0 = 0,2 ohm, R1 = 0,13 ohm. L1 = 24,0 nH (fórmula: 30 nH) por ajuste; C = 4,5 nF medido (fórmula: 50 nF). Condutor interno 45 nH.
A1 = curva V-I medida em BT x 1,012; A0 = A1 x razão A0/A1 do IEEE. Dados: Hadjicostas et al. (2023). Erros em `resultados/dps_ajuste.json`.
