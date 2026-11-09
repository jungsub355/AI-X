# cluster27_28/outputs

군집 27·28 작업의 산출물 폴더다. `..\tools\extract_cluster27_28.py`를 실행하면 다시 만들어진다.

- `cluster27_28_road.html` : 군집 건물, 주변 500m 건물(용도별 층), 표준노드링크 도로, 2022년 4월 정류장을 겹친 지도. git에 올라가지 않는다(`**/outputs/*.html`). **CARTO 키가 들어 있어 공유에 주의한다.**
- `cluster27_28_road.png` : 같은 내용 중 군집 건물, 도로, 정류장만 그린 확인용 그림. git에 올라갈 수 있다.
- `cluster27_28_허브분리_노선지도_2026-11-10.html` : 대규모·소규모 허브별 노선 대화형 지도(300,070 bytes). 세션 `9d2ca66a`의 scratchpad `map_build.py`로 만들었고 `extract_cluster27_28.py`로는 다시 만들어지지 않는다. git에 올라가지 않는다. **CARTO 키가 들어 있어 공유에 주의한다.** 다른 PC에 필요 없고, 필요하면 OMEN에서 복사한다.

다른 PC에서 다시 만들려면 `p2\.env`, `..\..\scheme_team\`, `p2\rawfiles\[2022-05-11]NODELINKDATA.zip`이 있어야 한다. handoff의 `## 남은 일` "필요한 비추적 파일" 표를 본다.
