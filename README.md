# Corrente no corpo humano por descargas atmosféricas, com e sem DPS

Estudo no ATP: descarga direta ou próxima à rede de média tensão, transformador, rede de baixa tensão, fiação da casa e uma pessoa tocando a tomada. O DPS segue o modelo IEEE de para-raios de ZnO, adaptado a um varistor de 275 V.

| Pasta | Conteúdo |
|---|---|
| `atpdraw/` | projetos `.acp` do ATPDraw; tensão induzida em `atpdraw/induzida/` |
| `atp/` | casos `.atp` equivalentes, gerados por código |
| `codigo/` | Python que monta, roda e confere os casos |
| `resultados/` | ajuste do DPS e valores de referência lidos pelos códigos |

Instruções, hipóteses e nomes dos casos: [LEIAME.md](LEIAME.md). Requer ATP/ATPDraw instalados (licença própria, não incluídos) e Python com NumPy e Matplotlib.
