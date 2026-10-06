"""subway_raw.csv(보정 전) vs subway_raw_보정후.csv(서울역 보정 후) 비교 (읽기 전용)
1) 파일 형식 : BOM, 줄바꿈, 줄 수, 헤더
2) 줄 단위 비교 : 달라진 줄이 모두 서울역 줄인지
3) 값 단위 비교 : 달라진 칸이 모두 '노선명'인지, 나머지 칸·행 순서는 그대로인지
4) 영향 : 노선명 변화표, 노선별 합계 변화, 역명 합계·전체 합계 불변 여부, 남은 중복
"""
import pandas as pd

A, B = './subway_raw.csv', './subway_raw_보정후.csv'
pd.set_option('display.width', 200)

# ---- 1) 파일 형식 ----
raw_a, raw_b = open(A, 'rb').read(), open(B, 'rb').read()
for name, raw in [(A, raw_a), (B, raw_b)]:
    print(f'{name} : {len(raw):,}바이트, BOM {raw.startswith(b"\xef\xbb\xbf")}, '
          f'CRLF {raw.count(b"\r\n"):,}개, LF만 {raw.count(b"\n") - raw.count(b"\r\n"):,}개')

lines_a = raw_a.decode('utf-8-sig').splitlines()
lines_b = raw_b.decode('utf-8-sig').splitlines()
print(f'줄 수 : {len(lines_a):,} / {len(lines_b):,}, 헤더 같음 : {lines_a[0] == lines_b[0]}')

# ---- 2) 줄 단위 ----
diff_lines = [i for i, (x, y) in enumerate(zip(lines_a, lines_b)) if x != y]
not_seoul = [i for i in diff_lines if lines_a[i].split(',')[3] != '서울역' or lines_b[i].split(',')[3] != '서울역']
print(f'\n달라진 줄 : {len(diff_lines):,}개, 그중 서울역이 아닌 줄 : {len(not_seoul)}개')

# ---- 3) 값 단위 (모든 칸을 글자 그대로 비교) ----
a = pd.read_csv(A, encoding='utf-8-sig', dtype=str)
b = pd.read_csv(B, encoding='utf-8-sig', dtype=str)
print(f'\n모양 : {a.shape} / {b.shape}, 컬럼 같음 : {list(a.columns) == list(b.columns)}')
changed = (a != b)
print('컬럼별 달라진 칸 수 :', changed.sum()[changed.sum() > 0].to_dict())
rows = changed.any(axis=1)
print('달라진 행의 역명 :', a.loc[rows, '역명'].value_counts().to_dict())
seoul = a['역명'] == '서울역'
print(f'서울역 행 {seoul.sum()}개 중 바뀐 행 {rows[seoul].sum()}개, 그대로인 행 {(~rows[seoul]).sum()}개')

# ---- 4) 영향 ----
print('\n[노선명 변화표] 행 = 보정 전, 열 = 보정 후 (서울역 행만)')
print(pd.crosstab(a.loc[seoul, '노선명'], b.loc[seoul, '노선명'], margins=True, margins_name='합계').to_string())

num = ['승차총승객수', '하차총승객수', '승하자총승객수']
na, nb = a.astype({c: float for c in num}), b.astype({c: float for c in num})
line_a, line_b = na.groupby('노선명')[num].sum(), nb.groupby('노선명')[num].sum()
lines = line_a.index.union(line_b.index)
delta = line_b.reindex(lines, fill_value=0) - line_a.reindex(lines, fill_value=0)
print('\n[노선별 합계 변화] (보정 후 - 보정 전, 변한 노선만)')
print(delta[(delta != 0).any(axis=1)].round(0).to_string())
print('\n전체 합계 같음 :', (na[num].sum() == nb[num].sum()).all(),
      '/ 역명별 합계 같음 :', na.groupby('역명')[num].sum().equals(nb.groupby('역명')[num].sum()))

key = ['사용일자', '노선명', '역명']
for name, d in [('보정 전', a), ('보정 후', b)]:
    dup = d[d.duplicated(key, keep=False)]
    print(f'\n[{name}] 같은 날·노선·역이 2행 이상 : {len(dup):,}행', dup.groupby(['노선명', '역명']).size().to_dict())
