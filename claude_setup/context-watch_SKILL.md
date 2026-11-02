---
name: context-watch
description: 지금 세션의 컨텍스트 크기를 보여 준다. 20만 배수 초과 알림은 Stop 훅이 자동으로 띄운다.
disable-model-invocation: true
---

# 컨텍스트 확인 (context-watch)

자동 알림은 이 스킬이 아니라 `settings.json`의 Stop 훅이 보낸다. 훅이 응답이 끝날 때마다 `context_watch.py`를 실행하고, 컨텍스트가 20만의 배수를 새로 넘으면 세션 교체 권고 문구를 띄운다. 세션별 기록은 `state\` 폴더에 있다.

사용자가 `/context-watch`로 부르면 그것을 아래 명령 1회 실행 허락으로 본다.

```powershell
D:\1_workspace\0.python\AI-X\p2\.venv\Scripts\python.exe C:\Users\jsgold\.claude\skills\context-watch\context_watch.py --now <대화 기록 jsonl>
```

대화 기록은 `C:\Users\jsgold\.claude\projects\<프로젝트>\<세션ID>.jsonl`이다. 세션 ID는 scratchpad 경로에서 얻는다. 결과를 한 줄로 알리고, 20만을 넘었으면 주제가 끝났을 때 세션을 바꾸라고 덧붙인다.
