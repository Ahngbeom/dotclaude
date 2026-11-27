---
name: result-capture
description: Use when reporting work whose result is visible on screen (UI change, visible bug fix, QA result) to Jira, Confluence, an MR/PR, or an Artifact, to decide on and attach a screenshot or short video after the user approves. Captures only in an environment listed in ~/.claude/result-capture.local.md; with no such file, nothing is captured. Not for work with no visible change.
---

# 결과 캡처 첨부

화면에 보이는 작업 결과를 시드 데이터 환경에서만 캡처하고, 사용자가 확인·승인한 뒤에만 보고 채널에 첨부한다.

## 절차

```mermaid
flowchart TD
  A[결과가 화면에 보이는가] -- 아니오 --> Z[캡처하지 않음]
  A -- 예 --> B[허용 환경으로 판정되는가]
  B -- 아니오 --> Y[캡처하지 않고 이유와 다시 찍는 방법을 알림]
  B -- 예 --> C[무엇을 어디에 붙일지 질문]
  C -- 거절 --> Z
  C -- 승인 --> D[캡처·축소]
  D --> E[찍은 파일을 보여 줌]
  E -- 승인 --> F[업로드·본문 삽입]
  E -- 다시 --> D
  F --> G[첨부 위치 링크 보고]
```

1. **판단**: 화면 변화가 없으면 묻지 않고 끝낸다.
2. **환경 확인**: 아래 "허용 환경"으로 판정한다. 판정되지 않으면 여기서 멈춘다. 캡처 계획을 묻지 않고, 찍지 않는 이유와 목록 항목의 "다시 찍기" 방법을 알린다.
3. **질문**: 한 번에 묻는다. 무엇을(화면, 전후 쌍, 영상 길이), 어느 채널에.
4. **캡처**: 아래 "캡처"를 따른다.
5. **확인**: 사용자가 파일을 직접 보게 한다. 전체 절대 경로를 알리고(`open <경로>`로 열 수 있음), 사용자가 다른 기기에서 보고 있으면 `SendUserFile`로 보낸다. 모델이 `Read`로 읽은 것은 사용자가 본 것이 아니다. 올릴 채널과 위치를 함께 밝히고, 그 파일을 올려도 된다는 명시적 답을 다음 사용자 메시지로 받은 뒤에만 업로드한다. 모호한 답은 승인으로 보지 않는다.
6. **업로드**: `references/upload.md`의 채널별 방법을 쓴다.
7. **보고**: 어느 채널 어디에 붙었는지 링크로 알린다.

## 허용 환경

- 판정은 화면 내용이 아니라 도구나 명령의 결과로만 한다. "시드 데이터처럼 보인다"는 판정 근거가 아니다.
- 이 머신의 허용 목록은 `~/.claude/result-capture.local.md`에 있다. 이 파일은 캡처 선호 설정이 아니라 캡처해도 되는 환경의 목록이다. 형식은 `references/environments.example.md`를 따른다.
- 목록 파일이 없으면 어떤 환경도 허용되지 않는다. 찍지 않고, 그 파일을 `references/environments.example.md` 형식으로 만들어야 캡처할 수 있다고 알린다.
- 목록이 있어도 어느 항목으로도 판정되지 않으면 찍지 않는다. 로컬 스택이나 스테이징이라는 이유만으로 허용하지 않는다.

## 캡처

| 대상 | 방법 |
|---|---|
| 웹 화면 | Playwright `browser_take_screenshot` |
| 동작 흐름 | 아래 녹화 순서를 따름 |
| 영상 크기 | `ffmpeg`으로 30초 이하, 10MB 이하로 줄임 |

녹화 순서:

1. 허용 환경의 검수 도구가 남긴 녹화본이 있으면 그것을 쓴다.
2. 없으면 사용자에게 macOS 화면 기록(Cmd+Shift+5)으로 허용 환경을 연 브라우저 창이나 영역만 선택해 녹화하고 파일 경로를 알려 달라고 한다.
3. 사용자가 녹화를 맡기면 그 창 영역만 찍는다: `screencapture -V <초> -R <x,y,w,h> -k <out.mov>`.

`-R`이나 `-l` 없이 `-v`·`-V`로 화면 전체를 녹화하지 않는다. 다른 창과 알림이 함께 찍힌다.

파일은 scratchpad에 둔다.

## 금지

- 사용자 승인 전 업로드
- 캡처 파일을 저장소에 커밋
- GitHub PR에 업로드(공식 업로드 API 없음). Artifact에 올려 링크하거나 생략한다
