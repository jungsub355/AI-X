"""군집 27·28의 나이대, 상권, 수요 근거를 보유 자료로 계산한다.

A. 나이대 : 2022년 4월 행정동 생활인구의 연령 구성(밤 0–5시 = 거주자 근사, 낮 10–15시)
B. 상권 : 교재 1.4 업종(행정동, 상위 10개 업종)의 밤 인구 천 명당 사업체 수와 구성비
C. 수요 근거
   1) 군집 500 m 안 정류장의 시간대별 승하차와 서울 정류장 안에서의 위치
   2) 2022년 4월 마을버스 노선의 '승차 ÷ 300 m 안 인구'와 군집 인구를 곱한 잠재 승차 범위
   3) 군집 중심에 정류장 1개를 놓았을 때 300 m 안 인구의 마을버스 정류장 분포 내 위치
입력은 읽기만 하고 파일을 만들지 않는다. 값만 출력한다.
"""
import re
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import cluster2728_vs_seoul as v

HOURLY = v.RAW / "2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv"
R = 300


def dong_table():
    geo = gpd.read_file(v.DONG_GEO).to_crs(v.METRIC)
    geo["코드"] = geo["adm_cd2"].astype(str).str[:8]
    parts = geo["adm_nm"].str.split(" ", expand=True)
    geo["자치구"], geo["동"] = parts[1], parts[2]
    return geo.set_index("코드")[["자치구", "동"]].copy()


def read_lp():
    with zipfile.ZipFile(v.LP_ZIP) as z, z.open("LOCAL_PEOPLE_DONG_202204.csv") as f:
        lp = pd.read_csv(f, encoding="utf-8-sig", dtype={"행정동코드": str}, index_col=False)
    bands = {"0–19세": [], "20–39세": [], "40–64세": [], "65세 이상": []}
    for c in lp.columns:
        m = re.match(r"(남자|여자)(\d+)세", c)
        if not m or not c.endswith("생활인구수"):
            continue
        a = int(m.group(2))
        bands["0–19세" if a < 20 else "20–39세" if a < 40 else "40–64세" if a < 65 else "65세 이상"].append(c)
    print("연령 열 개수 :", {k: len(x) for k, x in bands.items()})
    for k, cols in bands.items():
        lp[k] = lp[cols].sum(axis=1)
    return lp, list(bands)


def part_age(d):
    lp, bands = read_lp()
    cols = bands + ["총생활인구수"]
    night = lp[lp["시간대구분"].isin(range(0, 6))].groupby("행정동코드")[cols].mean()
    day = lp[lp["시간대구분"].isin(range(10, 16))].groupby("행정동코드")[cols].mean()
    t = pd.DataFrame(index=d.index)
    for b in bands:
        t[f"밤 {b} 비율"] = night[b] / night["총생활인구수"]
        t[f"낮 {b} 비율"] = day[b] / day["총생활인구수"]
    print(f"\n=== A. 나이대 (행정동 {t.dropna().shape[0]}개) ===")
    for name in v.DONGS:
        mask = ((d["자치구"] == "종로구") & (d["동"] == name)).to_numpy()
        print(f"{name} 밤 인구 {night.reindex(d.index)['총생활인구수'][mask].iloc[0]:,.0f}명, 낮 인구 {day.reindex(d.index)['총생활인구수'][mask].iloc[0]:,.0f}명")
        v.report(f"{name} 연령 구성 / 서울 행정동", list(t.columns), [False] * t.shape[1], t[mask].to_numpy()[0], t[~mask].to_numpy())
    return night


def part_biz(d, night):
    raw = pd.read_csv(v.BIZ, encoding="utf-8-sig", header=None, dtype=str)
    biz = raw.iloc[3:].set_axis(["자치구", "동"] + [f"{u}_{k}" for u, k in zip(raw.iloc[1, 2:], raw.iloc[2, 2:])], axis=1)
    cols = list(biz.columns[2:])
    biz[cols] = biz[cols].replace("-", "0").apply(v.num)
    biz = biz[(biz["자치구"] != "합계") & (biz["동"] != "소계")].set_index(["자치구", "동"])
    firm = [c for c in cols if c.endswith("사업체수")]
    t = d.join(biz[cols], on=["자치구", "동"])
    pop = night.reindex(d.index)["총생활인구수"]
    out = pd.DataFrame(index=d.index)
    total = t[firm].sum(axis=1).where(lambda s: s > 0)
    for c in firm:
        n = c.replace("_사업체수", "")
        out[f"{n} (천 명당)"] = t[c] * 1000 / pop
        out[f"{n} (구성비)"] = t[c] / total
    print("\n=== B. 상권 (교재 1.4, 상위 10개 업종 사업체 수) ===")
    for name in v.DONGS:
        mask = ((d["자치구"] == "종로구") & (d["동"] == name)).to_numpy()
        print(f"{name} 상위 10업종 사업체 합 {total[mask].iloc[0]:,.0f}개")
        v.report(f"{name} 업종 / 서울 행정동", list(out.columns), [False] * out.shape[1], out[mask].to_numpy()[0], out[~mask].to_numpy())


def read_stops():
    s = pd.read_csv(v.STOPS, encoding="cp949", dtype={"STDR_DE": str, "STTN_NO": str}, index_col=False)
    s = s[(s["STDR_DE"] == v.DAY) & (s["CRDNT_X"] > 120) & (s["CRDNT_Y"] > 30)]
    s = s[s["STTN_NO"].fillna("~") != "~"].copy()
    s["STTN_NO"] = s["STTN_NO"].str.zfill(5)      # 정류장 파일은 앞자리 0이 없고 승하차 파일은 있다
    s = s.drop_duplicates("STTN_NO").reset_index(drop=True)
    s[["x", "y"]] = v.lonlat_xy(s["CRDNT_X"], s["CRDNT_Y"])
    return s


def part_stops(s, clusters):
    h = pd.read_csv(HOURLY, encoding="cp949", dtype=str)
    assert h.shape[1] == 55, h.shape
    vals = h.iloc[:, 6:54].apply(lambda c: pd.to_numeric(c, errors="coerce")).fillna(0)
    vals["ARS"] = h.iloc[:, 4].astype(str).str.zfill(5).to_numpy()
    g = vals.groupby("ARS").sum() / v.N_DAYS
    on, off = g.iloc[:, 0::2].to_numpy(), g.iloc[:, 1::2].to_numpy()
    m = pd.DataFrame({"승차": on.sum(1), "하차": off.sum(1), "아침승차": on[:, 7:9].sum(1), "저녁하차": off[:, 17:20].sum(1)}, index=g.index)
    m["아침승차비"] = m["아침승차"] / m["승차"].where(lambda x: x > 0)
    m["저녁하차비"] = m["저녁하차"] / m["하차"].where(lambda x: x > 0)
    m["주거형지수"] = (m["아침승차"] + 1) / (m["저녁하차"] + 1)
    s = s.join(m, on="STTN_NO")
    ref = s[s["승차"].fillna(0) + s["하차"].fillna(0) > 0]
    print(f"\n=== C-1. 군집 500 m 안 정류장 (서울 승하차 정류장 {len(ref):,}곳 기준, 값은 하루 평균) ===")
    for no, C in clusters.items():
        d = cKDTree(C).query(s[["x", "y"]].to_numpy())[0]
        near = s[d <= 500].assign(거리=d[d <= 500]).sort_values("거리")
        print(f"[군집 {no}] 500 m 안 정류장 {len(near)}곳, 승차 합 {near['승차'].sum():,.0f}, 하차 합 {near['하차'].sum():,.0f}, "
              f"아침 승차 합 {near['아침승차'].sum():,.0f}, 저녁 하차 합 {near['저녁하차'].sum():,.0f}")
        for _, r in near.head(12).iterrows():
            if pd.isna(r["승차"]):
                print(f"  {r['STTN_NO']} {r['STTN_NM']} {r['거리']:.0f} m : 승하차 자료 없음")
                continue
            _, p1, _, _ = v.rank_test(r["승차"], ref["승차"].to_numpy())
            _, p2, _, _ = v.rank_test(r["주거형지수"], ref["주거형지수"].to_numpy())
            print(f"  {r['STTN_NO']} {r['STTN_NM']} {r['거리']:.0f} m : 승차 {r['승차']:,.0f}(백분위 {p1 * 100:.0f}%), 하차 {r['하차']:,.0f}, "
                  f"아침 승차 비 {r['아침승차비']:.2f}, 저녁 하차 비 {r['저녁하차비']:.2f}, 아침승차÷저녁하차 {r['주거형지수']:.2f}(백분위 {p2 * 100:.0f}%)")


def part_route_demand(B, clusters):
    tree = cKDTree(B["xy"][B["home"]])
    people = B["people"][B["home"]]

    r = pd.read_csv(v.ROUTE_STOPS, encoding="cp949", dtype=str, usecols=["STDR_DE", "ROUTE_NM", "STTN_NO", "CRDNT_X", "CRDNT_Y"])
    r = r[(r["STDR_DE"] == v.DAY)].dropna()
    r["x0"], r["y0"] = pd.to_numeric(r["CRDNT_X"], errors="coerce"), pd.to_numeric(r["CRDNT_Y"], errors="coerce")
    r = r[(r["x0"] > 120) & (r["y0"] > 30)].drop_duplicates(["ROUTE_NM", "STTN_NO"]).reset_index(drop=True)
    r["kind"] = r["ROUTE_NM"].map({n: v.route_kind(n) for n in r["ROUTE_NM"].unique()})
    r = r[r["kind"] == "마을"].reset_index(drop=True)
    r[["x", "y"]] = v.lonlat_xy(r["x0"], r["y0"])

    b = pd.read_csv(v.BOARD, encoding="cp949", dtype=str)
    b = b.set_axis(["일자", "노선번호", "노선명", "ARS", "역명", "승차", "하차", "등록일"], axis=1)
    b = b[b["일자"].str.startswith("202204")]
    route_day = v.num(b["승차"]).groupby(b["노선번호"]).sum() / v.N_DAYS

    rows = []
    for name, g in r.groupby("ROUTE_NM"):
        idx = set().union(*tree.query_ball_point(g[["x", "y"]].to_numpy(), R))
        rows.append({"노선": name, "정류장": len(g), "인구": people[list(idx)].sum() if idx else 0, "승차": route_day.get(name, np.nan)})
    t = pd.DataFrame(rows)
    print(f"\n=== C-2. 마을버스 노선 수요 비율 (노선 {len(t)}개, 승차 자료 있음 {t['승차'].notna().sum()}개) ===")
    t = t[t["승차"].notna() & (t["인구"] > 0)].copy()
    t["비율"] = t["승차"] / t["인구"]
    ratio = np.percentile(t["비율"], [10, 25, 50, 75, 90])
    print("하루 승차 10/50/90% :", np.round(np.percentile(t["승차"], [10, 50, 90])), "/ 300 m 안 인구 10/50/90% :", np.round(np.percentile(t["인구"], [10, 50, 90])))
    print("승차 ÷ 300 m 안 인구 10/25/50/75/90% :", np.round(ratio, 3))
    print(f"스피어만 상관(노선 승차, 300 m 안 인구) : {t[['승차', '인구']].corr(method='spearman').iloc[0, 1]:.3f}")

    stop_pop = np.array([people[i].sum() for i in tree.query_ball_point(r.drop_duplicates('STTN_NO')[['x', 'y']].to_numpy(), R)])
    print(f"\n=== C-3. 군집 수요 규모 (마을버스 정류장 {len(stop_pop):,}곳의 300 m 안 인구 : 10/50/90% = {np.round(np.percentile(stop_pop, [10, 50, 90]))}) ===")
    for no, C in clusters.items():
        c0 = C.mean(axis=0)
        one = people[tree.query_ball_point(c0, R)].sum()
        idx = set().union(*tree.query_ball_point(C, R))
        union = people[list(idx)].sum()
        p, pct, _, _ = v.rank_test(one, stop_pop)
        low, mid, high = union * ratio[0], union * ratio[2], union * ratio[4]
        print(f"[군집 {no}] 중심 300 m 안 인구 {one:,.0f}명 : 마을버스 정류장 분포 백분위 {pct * 100:.1f}%, 양측 p={p:.4f}")
        print(f"  건물 300 m 합집합 인구 {union:,.0f}명, 이를 마을버스 비율에 곱한 하루 승차 추정 : {low:,.0f} / {mid:,.0f} / {high:,.0f} (10/50/90%)")

    # 민감도 : 용도가 비어 있는 건물도 주거로 보고 집계구 인구를 나눈다
    B2 = dict(B)
    B2["home"] = B["home"] | ~B["use_ok"]
    alt = v.allocate_people(B2)
    tree2 = cKDTree(B2["xy"][B2["home"]])
    alt_h = alt[B2["home"]]
    print("\n[민감도] 용도 결측 건물을 주거에 포함한 인구")
    for no, C in clusters.items():
        idx = set().union(*tree2.query_ball_point(C, R))
        union = alt_h[list(idx)].sum()
        one = alt_h[tree2.query_ball_point(C.mean(axis=0), R)].sum()
        print(f"[군집 {no}] 중심 300 m 안 {one:,.0f}명, 건물 300 m 합집합 {union:,.0f}명, "
              f"하루 승차 추정 {union * ratio[0]:,.0f} / {union * ratio[2]:,.0f} / {union * ratio[4]:,.0f}")


def main():
    d = dong_table()
    night = part_age(d)
    part_biz(d, night)
    clusters = {}
    for no, path in v.TEAM_LISTS.items():
        t = pd.read_csv(path, encoding="utf-8-sig")
        clusters[no] = v.lonlat_xy(t["경도"], t["위도"])
    part_stops(read_stops(), clusters)
    B = v.read_buildings()
    B["people"] = v.allocate_people(B)
    part_route_demand(B, clusters)
    v.log("끝")


if __name__ == "__main__":
    main()
