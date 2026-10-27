"""받은 DEM zip이 깨졌는지 점검한다 : 파일 크기·서명, zip 목록(이름·압축 방식·크기), CRC 검사, 끝부분 구조.

사용 : python dem_zip_check.py <zip 경로>
파일은 쓰지 않는다(압축도 풀지 않는다).
"""
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
path = Path(sys.argv[1])
data_head = path.read_bytes()[:16] if path.stat().st_size < 64 else open(path, 'rb').read(16)
size = path.stat().st_size
print(f'파일 : {path.name}, 크기 {size:,} bytes')
print('앞 16바이트 :', data_head.hex(' '), '/ zip 서명(50 4b 03 04)인가 :', data_head[:4] == b'PK\x03\x04')
with open(path, 'rb') as f:
    f.seek(max(0, size - 66000))
    tail = f.read()
eocd = tail.rfind(b'PK\x05\x06')
print('끝부분 중앙 디렉터리 끝 표시(EOCD) :', '있음' if eocd >= 0 else '없음 (파일이 중간에 끊겼을 수 있음)')
print('ZIP64 표시 :', '있음' if tail.rfind(b'PK\x06\x06') >= 0 else '없음')

METHOD = {0: '저장(무압축)', 8: 'Deflate', 9: 'Deflate64', 12: 'BZIP2', 14: 'LZMA', 93: 'Zstandard', 99: 'AES 암호화'}
try:
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        print(f'zip 안 파일 {len(infos)}개')
        for i in infos[:40]:
            name = i.filename if i.flag_bits & 0x800 else i.filename.encode('cp437').decode('cp949', 'replace')
            print(f'  {name} | 방식 {METHOD.get(i.compress_type, i.compress_type)} | 원본 {i.file_size:,} / 압축 {i.compress_size:,}'
                  f' | 암호 {"예" if i.flag_bits & 0x1 else "아니오"} | UTF-8 이름 {"예" if i.flag_bits & 0x800 else "아니오"}')
        if len(infos) > 40:
            print(f'  ... 외 {len(infos) - 40}개')
        methods = {i.compress_type for i in infos}
        if methods <= {0, 8, 12, 14}:
            bad = z.testzip()
            print('CRC 검사 :', '모두 정상' if bad is None else f'깨진 파일 {bad}')
        else:
            print('CRC 검사 : 파이썬 zipfile이 지원하지 않는 압축 방식이 있어 건너뜀', methods)
except zipfile.BadZipFile as e:
    print('zip으로 열 수 없음 :', e)
