"""DEM zip 안의 ERDAS Imagine(.img, HFA) 파일 머리 정보를 표준 라이브러리로 읽는다.

- 노드 트리, 래스터 크기·자료형·블록 크기, 좌표 범위(Map_Info), 투영 이름, 블록 압축 여부
- 블록이 무압축이면 값의 최솟값·최댓값도 본다
사용 : python dem_img_info.py <zip 경로>      (파일은 쓰지 않는다)
"""
import re
import struct
import sys
import zipfile
from array import array
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
zpath = Path(sys.argv[1])
with zipfile.ZipFile(zpath) as z:
    member = next(i for i in z.infolist() if i.filename.lower().endswith('.img'))
    data = z.read(member)
print(f'{member.filename} : {len(data):,} bytes, 머리 표시 {data[:15]!r}')
assert data[:15] == b'EHFA_HEADER_TAG', 'ERDAS Imagine(HFA) 파일이 아님'

hdr = struct.unpack_from('<I', data, 16)[0]
_, _, root, _, _ = struct.unpack_from('<IIIHI', data, hdr)


def entry(ptr):
    nxt, _, _, child, dptr, dsize = struct.unpack_from('<6I', data, ptr)
    name = data[ptr + 24:ptr + 88].split(b'\0')[0].decode('latin1')
    typ = data[ptr + 88:ptr + 120].split(b'\0')[0].decode('latin1')
    return {'next': nxt, 'child': child, 'data': dptr, 'size': dsize, 'name': name, 'type': typ}


nodes = []


def walk(ptr, depth=0):
    while ptr:
        e = entry(ptr)
        nodes.append(e)
        print(f"{'  ' * depth}- {e['name']} ({e['type']}, {e['size']} bytes)")
        if e['child']:
            walk(e['child'], depth + 1)
        ptr = e['next']


walk(root)
PIXEL = ['u1', 'u2', 'u4', 'u8', 's8', 'u16', 's16', 'u32', 's32', 'f32', 'f64', 'c64', 'c128']

layer = next(n for n in nodes if n['type'] == 'Eimg_Layer')
w, h, _, ptype, bw, bh = struct.unpack_from('<iiHHii', data, layer['data'])
print(f"\n래스터 {layer['name']} : {w} × {h} 칸, 자료형 {PIXEL[ptype]}, 블록 {bw} × {bh}")

mi = next((n for n in nodes if n['type'] == 'Eprj_MapInfo'), None)
if mi:
    p = mi['data']
    cnt = struct.unpack_from('<I', data, p)[0]; p += 8
    pro = data[p:p + cnt].split(b'\0')[0].decode('latin1'); p += cnt
    vals = []
    for _ in range(3):
        p += 8
        vals.append(struct.unpack_from('<dd', data, p)); p += 16
    cnt = struct.unpack_from('<I', data, p)[0]; p += 8
    units = data[p:p + cnt].split(b'\0')[0].decode('latin1')
    (ulx, uly), (lrx, lry), (pw, ph) = vals
    print(f'투영 이름 : {pro}, 단위 : {units}')
    print(f'왼쪽 위 칸 중심 ({ulx:,.1f}, {uly:,.1f}), 오른쪽 아래 칸 중심 ({lrx:,.1f}, {lry:,.1f}), 칸 크기 {pw} × {ph}')
    print(f'범위 가로 {(lrx - ulx + pw) / 1000:.1f}km × 세로 {(uly - lry + ph) / 1000:.1f}km')

proj = next((n for n in nodes if n['type'] == 'Eprj_ProParameters'), None)
if proj:
    raw = data[proj['data']:proj['data'] + proj['size']]
    print('투영 정보 글자 :', [s.decode('latin1') for s in re.findall(rb'[ -~]{4,}', raw)])
    doubles = [struct.unpack_from('<d', raw, i)[0] for i in range(0, len(raw) - 7)]
    print('투영 정보 안의 그럴듯한 실수(중앙 경선·원점·가산값 후보) :',
          sorted({round(d, 6) for d in doubles if 1e-3 < abs(d) < 1e8 and abs(d - round(d, 6)) < 1e-9})[:30])

dms = next((n for n in nodes if n['type'] == 'Edms_State'), None)
if dms:
    nblk, _, _, comp = struct.unpack_from('<iiiH', data, dms['data'])
    p = dms['data'] + 14 + 8
    blocks = [struct.unpack_from('<hIiHH', data, p + 14 * i) for i in range(nblk)]
    comps = {b[4] for b in blocks}
    print(f'블록 {nblk}개, 블록 압축 방식 {sorted(comps)} (0 = 무압축)')
    if comps == {0} and PIXEL[ptype] in ('f32', 's16', 'u16', 's32'):
        code = {'f32': 'f', 's16': 'h', 'u16': 'H', 's32': 'i'}[PIXEL[ptype]]
        vals = array(code)
        for _, off, size, valid, _ in blocks:
            if valid:
                vals.frombytes(data[off:off + size])
        finite = [v for v in vals if v == v and -500 < v < 3000]
        print(f'값 {len(vals):,}개 중 -500~3000 사이 {len(finite):,}개, 최솟값 {min(finite):.1f}, 최댓값 {max(finite):.1f}')
