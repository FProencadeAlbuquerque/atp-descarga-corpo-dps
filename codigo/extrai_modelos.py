"""Extrai, de projetos .acp existentes, um registro modelo de cada componente."""
import re, zipfile
from pathlib import Path
SRC = {'C:/EMTP/atpdraw/projects/Sistema2.acp': ['LCC', 'PROBE_I', 'PROBE_V', 'HEIDLER', 'SPLITTER', 'RESISTOR', 'IND_RP', 'NLRES92', 'CAP_RS', 'RLC3'],
       'C:/EMTP/atpdraw/projects/CBA.acp': ['RLC'], 'C:/ATP/Projects/degrau_mono.acp': ['LINEZT_1']}
out = Path(__file__).parent / 'modelos'
for f, names in SRC.items():
    z = zipfile.ZipFile(f); b = z.read(z.namelist()[0])
    c = [(m.start(), m.group(2).decode()) for m in re.finditer(rb'.\x00\x02\x00.{11}.{8}.{6}(.)\x00\x00\x00([A-Z0-9_]{1,12}\.SUP)', b, re.S)]
    k = [m.start() for m in re.finditer(rb'\x1e\x00\x02\x00..\x00\x00\x00\x00', b, re.S)]
    cuts = sorted([x for x, _ in c] + k + [len(b)])
    for n in names:
        # menor registro do tipo: sem fios coloridos (que o padrao acima nao separa) embutidos
        o = min((x for x, y in c if y == n + '.SUP'), key=lambda x: cuts[cuts.index(x) + 1] - x)
        (out / f'{n}.bin').write_bytes(b[o:cuts[cuts.index(o) + 1]])
    if 'Sistema2' in f:
        (out / 'cabecalho.bin').write_bytes(b[:c[0][0]])
        (out / 'conexao.bin').write_bytes(b[k[1]:k[1] + 66])
        (out / 'fim.bin').write_bytes(b[-10:])
        r = out / 'RLC3.bin'                     # ultimo registro do arquivo: tira o encerramento
        r.write_bytes(r.read_bytes()[:-78])       # 10 do encerramento + 68 de um fio colorido
# linha trifasica por modos e chave de disrupcao
z = zipfile.ZipFile('C:/ATP/Projects/Degrau_linha.acp'); b = z.read(z.namelist()[0]); (out / 'LINEZT_3.bin').write_bytes(b[2333:4672])
z = zipfile.ZipFile('C:/ATP/Projects/All.acp'); b = z.read(z.namelist()[0])
o = b.find(b'SWITCHVC.SUP') - 33; (out / 'SWITCHVC.bin').write_bytes(b[o:b.find(b'DIODE.SUP', o) - 33])
