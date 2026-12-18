"""Generate an unloaded bench-only assembly delta from the original Y19 release."""
from pathlib import Path
import csv
import io
import zipfile

src = Path('GUNCEL_Y19')
out = Path('output')
omit = {'F5', 'F6', 'J20', 'J22', *(f'RV{i}' for i in range(1, 7))}


def read(pattern, delimiter=','):
    with next(src.glob(pattern)).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f, delimiter=delimiter))


def encode(rows, delimiter=','):
    stream = io.StringIO(newline='')
    csv.writer(stream, delimiter=delimiter).writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


bom_head, *bom = read('*BOM_JLC.csv')
cpl_head, *cpl = read('*CPL_JLC.csv')
part_head, *parts = read('*parca_listesi.csv', ';')
refs = {r[0] for r in cpl}
if len(refs) != 278 or not omit <= refs:
    raise ValueError('Unexpected Y19 source')
new_bom = []
for row in bom:
    group = [ref.strip() for ref in row[1].split(',') if ref.strip() not in omit]
    if not group:
        continue
    if set(group) == {'U12', 'U17'}:
        row[0] = 'ADS1115IDGSR (U12 0x48 / U17 0x49)'
    row[1] = ','.join(group)
    new_bom.append(row)
new_cpl = [r for r in cpl if r[0] not in omit]
for r in parts:
    if r[0] in omit:
        r[6:] = ['DNP', 'Y19-B0 yüksüz tezgâh • takılmayacak']
bom_refs = [ref for r in new_bom for ref in r[1].split(',')]
expected = refs - omit
if not (set(bom_refs) == {r[0] for r in new_cpl} ==
        {r[0] for r in parts if r[6] == 'montaj'} == expected
        and len(new_cpl) == len(bom_refs) == len(expected)
        and {r[0] for r in parts if r[6] == 'DNP'} == omit):
    raise ValueError('BOM/CPL/parts mismatch')
notice = f"""EV40 Y19-B0   /   YALNIZCA YÜKSÜZ TEZGÂH İNCELEMESİ
Asansöre bağlanmaz. Saha veya seri üretim onayı yoktur. Haricî yük bağlanmaz.
Bu varyantta J20 ve J22 klemensleri, F5 ve F6 yuvaları ve sigortaları ile
RV1–RV6 takılmaz. Boş yerler köprülenmez. J7–J9 haricî besleme alabilir.
Önceden dizilmiş kartlar bu dosyalarla fiziksel olarak değişmez.
PCB bakırı Y19 ile aynıdır. J1 alt yüz elle montaj kapsamındadır.
{len(new_bom)} BOM satırı, {len(new_cpl)} CPL konumu. DNP = {', '.join(sorted(omit))}.
Teknik rehberdeki klemensler ana kartın tasarım referansıdır. B0 için bu liste geçerlidir.
U17 ve J24 ölçümleri kalibre edilmemiştir. Güç ve valf testleri kapsam dışıdır.
"""
path = out / 'Y19_B0_YUKSUZ_TEZGAH.zip'
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('00_OKU_BENI.txt', notice.encode('utf-8-sig'))
    z.writestr('B0_BOM.csv', encode([bom_head]+new_bom))
    z.writestr('B0_CPL.csv', encode([cpl_head]+new_cpl))
    z.writestr('B0_parcalar.csv', encode([part_head]+parts, ';'))
    for name in ('donanim', 'kullanici'):
        pdf = out / 'pdf' / f'EV40_Y19_{name}.pdf'
        z.write(pdf, pdf.name)
with zipfile.ZipFile(path) as z:
    if z.testzip():
        raise ValueError('ZIP verification failed')
print(path, len(new_bom), len(new_cpl))
