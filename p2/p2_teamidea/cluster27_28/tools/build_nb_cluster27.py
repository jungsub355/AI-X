"""p2_teamidea/01_군집27_노선설계.ipynb를 만들고 처음부터 실행해 출력까지 저장한다.

사용 (p2 가상환경) : build_nb_cluster27.py
셀은 cluster27_route_search.py, cluster27_stops.py, cluster27_figs.py의 함수를 부른다. 계산 코드를 노트북에 따로 복사하지 않는다.
오류가 나면 저장하지 않고 종료 코드 1로 끝난다. OMEN에서 실행에 1분 안팎 걸린다.
"""
import json
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEAM = HERE.parents[1]
NB_PATH = TEAM / "01_군집27_노선설계.ipynb"
KERNEL_DIR = TEAM.parent / "tools" / "_work" / "kernels" / "aixp2"

M, C = "markdown", "code"
CELLS = [
    (M, """# 군집 27 마을버스 노선 설계

고지대 버스 접근성 군집 중 종로구 군집 27(`종로구_8`, 개선 순위 1위)의 새 노선을 점수 체계로 고른다. 데이터 기준은 2022년 4월이다.

- 군집을 새로 만들지 않고, 팀원이 보낸 `scheme_team/군집27 취약건물.csv`의 건물 9개를 기준 건물로 그대로 쓴다.
- 이 건물들의 조건 : 종로구 주거 건물(단독·공동주택), 경사 10도 이상, 가장 가까운 정류장까지 300 m 초과, DBSCAN 반경 200 m, 최소 표본 5개
- 군집 28은 보류했다. 그래서 노선은 "허브 → 군집 27 → 회차 → 허브"까지다.
- 계산은 `cluster27_28/tools/`의 스크립트에 있고, 이 노트북은 단계별로 불러 결과를 보여 준다.
- 설명과 해석은 보고서 `reports/pdf/p2_군집27_마을버스노선설계_보고서_v3_정류장상세_2026-11-05.pdf`에 있다."""),
    (C, """import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "cluster27_28" / "tools"))
import cluster27_figs as figs
import cluster27_route_search as rs
import cluster27_stops as stops"""),
    (M, """## 1. 군집 27과 2022년 마을버스 기준값, 허브 점수

- **허브 통과 조건** : 지하철역이거나, 시내버스 노선이 2022 마을버스의 연계 허브 중앙값 이상인 곳. 시티투어(TOUR)와 심야 노선은 세지 않는다.
- **거리 한도** : 2022 마을버스 편도 길이 90% 값
- **허브 점수** : `H = (환승 + 크기 + 가까움) / 3`
  - 환승 = (노선 수 백분위 + 방향 수 백분위) / 2
  - 크기 = max(지하철 승하차량 백분위, 버스 운행 횟수 백분위)
  - 가까움 = 1 - 도로 거리 백분위"""),
    (C, "ctx = rs.prepare()"),
    (M, """## 2. 수요 회귀

2022년 4월 마을버스의 노선–정류장 승차를 300 m 안 연면적, 인구, 경사로 회귀한다. 인구는 2022년 집계구 인구를 2025년 2분기 집계구 경계로 주거 건물에 연면적 비례로 나눈 값이다.

교차 검증 R²가 0.1 미만이면 예측값을 쓰지 않고, 수요 항목을 정류장 300 m 안 평균 인구의 백분위로 바꾼다. 비교 기준은 개별 정류장이 아니라 2022 마을버스 노선별 정류장 평균 인구다. 후보도 노선 하나의 평균이어서 단위를 맞춘 것이다."""),
    (C, "rs.demand(ctx)"),
    (M, """## 3. 노선 후보

표준노드링크 위의 경로만 쓰고, 고속도로와 도시고속도로는 뺀다. 회차는 반대 방향 링크가 있는 표준노드링크 노드에서 할 수 있다고 본다. 회전 제한은 적용하지 않았고, 실제로 돌 수 있는지는 확인하지 못했다. 정류장은 군집 옆 통과 지점을 기준으로 2022 마을버스의 중앙값 간격마다 놓는다."""),
    (C, "rs.search(ctx)"),
    (M, """## 4. 노선 점수와 가중치 검정

- `S = 100 x (E + C + (1 - K)) / 3`
- `E = (포함 비율 + 수요 + 보행 부담 감소율) / 3`
- `C = (환승 + 접근) / 2`
- `K = (왕복 길이 백분위 + 마을버스 중복 구간 비율) / 2`
- 통과 조건 : 전체 길이가 2022 마을버스 90% 값 이하, 마을버스 중복 구간 비율 50% 미만
- 가중치 검정 : Dirichlet(1, 1, 1)에서 10,000번 뽑아 허브 묶음별 1위 유지율을 재고, 70% 이상이면 결론으로 쓴다."""),
    (C, "rs.judge(ctx)"),
    (M, "## 5. 기존 마을버스 점유 확인\n\n점수 상위 3개 후보와 겹치는 2022 마을버스 노선, 경로의 도로 이름과 차로 수를 본다. 표준노드링크에는 도로 폭 항목이 없다."),
    (C, "rs.occupancy(ctx)"),
    (M, "## 6. 민감도 : 군집 27 앞에서 돌 수 있다면\n\n군집 앞은 중간에 노드가 없는 긴 북악산로 링크 위에 있어, 본 순위 후보는 링크 끝의 노드까지 갔다가 돌아온다. 군집 앞에서 돌 수 있다고 가정한 후보를 따로 계산한다. 실제로 돌 수 있는지 확인하지 않은 가정이라 본 순위에 넣지 않는다."),
    (C, "rs.sensitivity(ctx)\nres = rs.result_of(ctx)"),
    (M, "## 7. 그림"),
    (C, "figs.fig_baseline(res);"),
    (C, "figs.fig_hubs(res);"),
    (C, "figs.fig_routes(res);"),
    (C, "figs.fig_cluster(res);"),
    (C, "figs.fig_score(res);"),
    (C, "figs.fig_turn(res);"),
    (C, "figs.fig_stability(res);"),
    (M, """## 8. 노선이 지나는 모든 정류장과 정리

위 점수의 정류장은 간격대로 놓은 점이다. 여기서는 2022-04-01 기존 정류장 중 경로 진행 방향 오른쪽 30 m 안에 있는 곳을 잡고, 앞뒤 간격이 2022 마을버스 90% 값을 넘는 구간에만 신규 정류장을 넣는다.

- **유지** : 양 끝 정류장, 군집 건물 300 m 안의 정류장
- **삭제 후보(사람 없음)** : 300 m 안 인구 10명 이하이고 건물 3개 이하
- **삭제 후보(겹침)** : 빼도 300 m 안 정류장을 잃는 인구가 10명 이하이고, 빼고 난 앞뒤 간격이 90% 값 이하. 조건이 맞으면 신규를 먼저 뺀다.
- 삭제 판단의 인구는 용도가 빈 건물까지 나눈 값이다. 사람이 있는 곳을 잘못 지우지 않기 위해서다."""),
    (C, "st = stops.run(res)"),
    (C, 'figs.fig_stop_map(res, st, "본 순위");'),
    (C, 'figs.fig_stop_strip(res, st, "본 순위");'),
    (C, 'figs.fig_stop_map(res, st, "회차 가정");'),
    (C, 'figs.fig_stop_strip(res, st, "회차 가정");'),
    (M, """## 9. 남은 일

- 경로 도로의 너비는 사용자가 로드뷰로 확인했다. 표준노드링크에는 폭 항목이 없다.
- 로드뷰 확인 : 군집 27 근처 회차 공간, 1위 노선의 회차 노드
- 군집 27 쪽 수요 근거 : 회귀가 약해 300 m 안 인구로 대체했고, 2022 마을버스 노선과 비교하면 후보의 인구가 매우 낮다.
- 배경 조사 : 상권, 공공시설, 나이대
- 군집 28 재개와 규정 원문 확인"""),
]


def label(kind, src, no):
    return f"# [셀 {no}]\n{src}" if kind == C else f"[셀 {no}]\n\n{src}"


def lines(text):
    return text.splitlines(keepends=True)


def main():
    from jupyter_client.kernelspec import KernelSpecManager
    from jupyter_client.manager import KernelManager

    nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    for no, (kind, src) in enumerate(CELLS, 1):
        cell = {"cell_type": kind, "id": uuid.uuid4().hex[:8], "metadata": {}, "source": lines(label(kind, src, no))}
        if kind == C:
            cell.update(execution_count=None, outputs=[])
        nb["cells"].append(cell)

    KERNEL_DIR.mkdir(parents=True, exist_ok=True)
    (KERNEL_DIR / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"], "display_name": "aix-p2", "language": "python"}), encoding="utf-8")
    ksm = KernelSpecManager()
    ksm.kernel_dirs = [str(KERNEL_DIR.parent)]
    km = KernelManager(kernel_name="aixp2", kernel_spec_manager=ksm)
    km.start_kernel(cwd=str(TEAM))
    kc = km.client()
    kc.start_channels()
    kc.wait_for_ready(timeout=120)
    t_all = time.time()
    try:
        for i, cell in enumerate(nb["cells"], 1):
            if cell["cell_type"] != C:
                continue
            t0 = time.time()
            msg_id = kc.execute("".join(cell["source"]))
            outputs, count, err = [], None, False
            while True:
                msg = kc.get_iopub_msg(timeout=1800)
                if msg["parent_header"].get("msg_id") != msg_id:
                    continue
                t, c = msg["msg_type"], msg["content"]
                if t == "status" and c["execution_state"] == "idle":
                    break
                if t == "execute_input":
                    count = c["execution_count"]
                elif t == "stream":
                    if outputs and outputs[-1]["output_type"] == "stream" and outputs[-1]["name"] == c["name"]:
                        outputs[-1]["text"] = lines("".join(outputs[-1]["text"]) + c["text"])
                    else:
                        outputs.append({"output_type": "stream", "name": c["name"], "text": lines(c["text"])})
                elif t in ("display_data", "execute_result"):
                    data = {k: (lines(v) if k.startswith("text/") and isinstance(v, str) else v) for k, v in c["data"].items()}
                    out = {"output_type": t, "data": data, "metadata": c.get("metadata", {})}
                    if t == "execute_result":
                        out["execution_count"] = c["execution_count"]
                    outputs.append(out)
                elif t == "error":
                    outputs.append({"output_type": "error", "ename": c["ename"], "evalue": c["evalue"], "traceback": c["traceback"]})
                    err = True
            cell["outputs"], cell["execution_count"] = outputs, count
            print(f"셀 {i:>3} {time.time() - t0:6.1f}s {'ERROR' if err else 'OK'}", flush=True)
            if err:
                # SystemExit는 error 뒤에 stderr 경고가 더 오므로 마지막 출력이 error라고 볼 수 없다.
                print("\n".join(next(o for o in reversed(outputs) if o["output_type"] == "error")["traceback"])[-3000:])
                sys.exit(f"오류로 멈춤 : 셀 {i}. 노트북은 저장하지 않았다")
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    NB_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"완료 : {NB_PATH} ({NB_PATH.stat().st_size / 1024:.0f}KB), 전체 {time.time() - t_all:.0f}s")


if __name__ == "__main__":
    main()
