# 도식 우선 보고와 결과 캡처(`result-capture`) 설계

- **날짜**: 2026-11-27
- **대상 repo**: `claude-config`
- **접근법**: korean-docs는 짧은 글과 도식을 맡고, 새 전역 스킬 `result-capture`가 캡처·승인·업로드를 맡는다 (브레인스토밍 접근 B)
- **상태**: 승인됨(2026-11-27), 구현 완료

## 1. 목표

현황·보고 글이 텍스트만으로 구성돼 독자가 읽고 이해하는 데 시간이 많이 든다. 텍스트는 핵심만 짧게 쓰고, 나머지 이해는 도식과 결과 캡처(스크린샷·짧은 영상)가 맡게 한다.

| 문제 | 바뀌는 것 |
|---|---|
| 글이 길어 읽는 비용이 큼 | 섹션마다 텍스트 예산을 두고, 넘치는 설명은 도식으로 옮긴다 |
| 도식이 거의 쓰이지 않음 | "그리기 전에 묻는다"를 "조건에 맞으면 기본으로 그린다"로 바꾼다 |
| 결과 화면을 글로 설명함 | 화면이 바뀐 작업은 캡처 첨부를 제안하고, 승인받으면 첨부한다 |

**성공 기준**

- 같은 입력으로 쓴 Jira 완료 코멘트·MR 본문·보고서에서 본문 텍스트 줄 수가 현재 스킬보다 줄고, 도식 조건에 해당하는 내용은 도식으로 나온다.
- 캡처는 시드 데이터 환경에서만 찍고, 사용자 승인 없이 외부 채널에 올라가는 경우가 없다.

## 2. 비목표와 실패 조건

- **비목표**: 영상 편집, 자막·주석 달기, 운영 환경 캡처, Slack 메시지와 커밋 메시지, 영어 문서.
- **비목표**: 도식 자동 lint. 이번에는 규칙·템플릿·체크리스트 수준에서 다룬다.
- **실패 조건**: 기술적으로 동작해도 다음 중 하나면 실패다.
  - 시드 데이터가 아닌 화면(실사용자 개인정보 가능성)이 캡처되거나 업로드됨
  - 사용자가 보기 전에 이미지가 외부 채널에 올라감
  - 도식이 글을 대신하지 못하고 같은 내용을 반복해 문서가 오히려 길어짐
  - 대상 채널에서 렌더링되지 않는 도식(예: Jira 본문의 Mermaid 코드)

## 3. 현 상태

- `global/skills/korean-docs/`: `SKILL.md`, `references/{style,layout,checklist}.md`, `templates/{mr-pr,jira-issue,jira-comment,report,tech-doc}.md`. 절차 3단계는 도식 판단을 `~/.claude/CLAUDE.md` Visuals 규칙에 맡긴다.
- `global/CLAUDE.md` "Audience by Channel"의 Visuals 항목은 "도식을 제안하고 그리기 전에 묻는다"이다.
- 이 Mac에서 쓸 수 있는 도구는 다음과 같다(2026-11-27 확인).

| 용도 | 도구 |
|---|---|
| 도식 렌더링 | `d2`, `dot` (`mmdc` 없음) |
| 웹 화면 스크린샷 | Playwright MCP `browser_take_screenshot` |
| 화면 녹화 | macOS `screencapture` |
| 영상 변환·축소 | `ffmpeg` |
| 녹화본이 이미 있는 경우 | 허용 환경의 검수 도구가 남긴 녹화본 (5.5) |

- 채널별 업로드 수단은 다음과 같다.

| 채널 | 수단 | 비고 |
|---|---|---|
| Jira | Atlassian MCP `uploadAttachmentToJiraIssue` | 1단계 결과 `fileId`를 `addOrEditJiraIssueComment`·`editJiraIssue`의 `inlineFileId`로 넘기면 본문에 삽입됨 |
| Confluence | Atlassian MCP `createConfluenceAttachment` | 로컬 curl 명령을 돌려줌 |
| GitLab MR | `glab api --method POST projects/:id/uploads -F file=@<path>` | 응답의 `markdown`을 본문에 넣음 |
| Artifact | Artifact 도구 asset 업로드 | 이미지·영상 |
| GitHub PR | 공식 업로드 API 없음 | 저장소 커밋은 하지 않는다. Artifact 링크로 대신하거나 생략 |

## 4. 접근법

| | 내용 | 판단 |
|---|---|---|
| A. korean-docs에 모두 넣기 | 템플릿 + `visuals.md` + `capture.md` | 스킬 하나지만 README를 쓸 때도 캡처 절차를 읽게 됨 |
| **B. 글쓰기와 캡처 분리 (선택)** | korean-docs는 짧은 글·도식, `result-capture`는 캡처·승인·업로드 | 역할이 분명하고 캡처를 QA 보고 등에서도 재사용 가능. 스킬 두 개와 `DIRS` 등록이 필요 |
| C. 전역 규칙만 변경 | Visuals 문단만 수정 | 템플릿·절차가 그대로라 결과물이 크게 바뀌지 않음 |

사용자가 B를 골랐다(2026-11-27).

## 5. 설계

### 5.1 원본 단일화

| 정보 | 원본 | 다른 곳의 처리 |
|---|---|---|
| 도식을 그리는 조건 | `global/CLAUDE.md` Visuals | korean-docs는 조건을 다시 적지 않고 `visuals.md`의 도식 선택표로 실행한다 |
| 채널별 도식 형식·렌더링 | `korean-docs/references/visuals.md` | `result-capture`는 이미지 업로드 표만 갖고, 도식 PNG 업로드는 그 표를 같이 쓴다 |
| 캡처 승인·시드 환경 규칙 | `result-capture/SKILL.md` | korean-docs는 "화면이 바뀐 작업이면 `result-capture`를 쓴다" 한 줄만 둔다 |
| 채널별 업로드 명령 | `result-capture/references/upload.md` | Jira에 도식 PNG를 올릴 때도 이 파일을 쓴다 |

### 5.2 전역 규칙 변경 (`global/CLAUDE.md` Visuals)

"propose the specific diagram and ask before drawing"을 "draw it by default and say in one line what it shows"로 바꾼다. 언어와 관계없이 모든 채널(영어 문서, Artifact 포함)에 적용한다(2026-11-27 사용자 결정). 2장의 "영어 문서" 비목표는 korean-docs 템플릿에만 해당한다. 조건(분기 있는 흐름이나 3단계 이상, 서비스·컴포넌트 간 호출, 상태 전이, 전후 구조)과 채널별 렌더링 문장은 유지한다. 수정 후 `scripts/sync-global.sh push`로 `~/.claude`와 맞춘다.

### 5.3 korean-docs 변경

**`references/layout.md`: 텍스트 예산 추가**

| 단위 | 상한 |
|---|---|
| 첫머리 요약 | 3줄 |
| 섹션 본문 | 문단 1개(3문장) 또는 목록 5항목 |

상한을 넘기는 설명이 도식 선택표의 유형이면 도식으로 옮기고, 텍스트에는 결론 한 줄만 남긴다.

**`references/visuals.md` 신설**

- 도식 선택표: 내용 유형 → 도식 종류

| 내용 | 도식 |
|---|---|
| 3단계 이상 절차, 분기 | 흐름도 |
| 서비스·컴포넌트 간 호출 | 시퀀스 |
| 상태 변화 | 상태도 |
| 변경 전후 구조 | 전후 도식 또는 Before/After 표 |
| 화면 변경 | 전후 스크린샷 (`result-capture`) |
| 시간 순서 사건 | 타임라인 |

- 채널별 형식: GitLab·GitHub·Obsidian은 Mermaid 코드 블록, Jira·Confluence는 `d2`로 만든 PNG를 첨부해 본문에 삽입, Artifact는 inline SVG(`artifact-diagramming` 로드).
- 도식 규칙: 한 도식에 한 메시지, 노드 라벨은 한국어, 노드는 화면 하나에 읽히는 수준. 도식 원본(`.d2`)과 PNG는 scratchpad에 두고 저장소에 커밋하지 않는다.
- 도식이 설명하는 내용은 텍스트에서 지운다(실패 조건 3).
- 도식 PNG 업로드 (Claude가 정한 안): 도식은 시드 데이터·화면을 담지 않으므로 별도 승인을 받지 않고, 본문 게시 승인에 포함한다. 실패 조건 2의 "이미지"는 캡처만 뜻한다.
- 초안과 게시 (Claude가 정한 안): 초안을 터미널로 돌려줄 때 Jira·Confluence용 도식은 본문에 `[도식: <파일명>.png]` 자리표시를 두고 PNG 경로를 함께 알린다. Claude가 직접 게시할 때는 `result-capture/references/upload.md`의 명령으로 올리고 자리표시를 삽입된 이미지로 바꾼다.

**템플릿**: 각 골격에 도식·화면 자리를 넣는다. 자리는 조건에 맞을 때만 채우고, 맞지 않으면 지운다.

| 템플릿 | 추가 위치 |
|---|---|
| `mr-pr.md` | `변경 사항` 아래 도식, 화면 변경이면 전후 캡처 |
| `jira-comment.md` 완료 | `변경 결과` 한 줄 바로 아래 전후 캡처·도식, 확인 방법은 2~3단계로 줄임 |
| `jira-issue.md` | 버그 `실제 결과`에 캡처, 작업 요청 `목표`에 필요 시 도식 |
| `report.md` | 장애 `타임라인`·`원인`에 타임라인·인과 도식, 분석·비교에 구조 도식 |
| `tech-doc.md` | 구조·흐름 섹션에 도식 |

**`SKILL.md` 절차**: 3단계를 "`visuals.md` 선택표에 맞는 내용은 도식으로 그린다"로 바꾸고, "결과 화면이 바뀐 작업이면 `result-capture`로 캡처 첨부를 제안한다" 단계를 추가한다.

**`references/checklist.md`**: 도식(V) 묶음을 추가한다.

- V1. 도식 선택표에 해당하는데 글로만 설명한 곳이 없는가
- V2. 도식과 텍스트가 같은 내용을 반복하지 않는가
- V3. 도식이 대상 채널에서 렌더링되는 형식인가

### 5.4 `result-capture` 스킬 (신설)

```
global/skills/result-capture/
├── SKILL.md
└── references/
    └── upload.md
```

**언제 쓰나**: 결과가 화면에 보이는 작업(UI 변경, 화면에 드러나는 버그 수정, 검수 결과)을 Jira·Confluence·MR/PR·Artifact에 보고할 때. 화면 변화가 없는 작업이면 묻지 않는다.

**절차**

```mermaid
flowchart TD
  A[결과가 화면에 보이는가] -- 아니오 --> Z[캡처하지 않음]
  A -- 예 --> B[시드 데이터 환경인가]
  B -- 아니오 --> Y[캡처하지 않고 이유를 알림]
  B -- 예 --> C[무엇을 어디에 붙일지 사용자에게 질문]
  C -- 거절 --> Z
  C -- 승인 --> D[캡처·축소]
  D --> E[찍은 파일을 사용자에게 보여 줌]
  E -- 승인 --> F[채널에 업로드·본문 삽입]
  E -- 다시 --> D
  F --> G[첨부 위치 링크 보고]
```

1. **판단**: 화면 변화가 있는지 본다. 없으면 끝낸다.
2. **환경 확인**: 시드 데이터 환경에서만 찍는다(5.5). 아니면 찍지 않고 그 사실과 시드 환경에서 다시 찍는 방법을 알린다.
3. **질문**: 한 번에 묻는다. 무엇을(화면, 전후 쌍, 영상 길이), 어느 채널에.
4. **캡처**: 웹은 Playwright 스크린샷, 동작은 짧은 녹화. 허용 환경의 검수 도구가 남긴 녹화본이 있으면 그것을 쓴다. 영상은 `ffmpeg`으로 30초 이하·10MB 이하로 줄인다.
5. **확인**: 찍은 파일을 사용자에게 보여 주고 승인받는다. 이 승인 전에는 업로드하지 않는다.
6. **업로드**: `references/upload.md`의 채널별 명령을 쓴다. GitHub PR은 업로드하지 않고 Artifact 링크를 쓰거나 생략한다.
7. **보고**: 어느 채널 어디에 붙었는지 링크로 알린다.

파일은 scratchpad에 두고 저장소에 커밋하지 않는다.

### 5.5 시드 데이터 환경

사용자가 정한 규칙은 "시드 데이터 환경에서만 찍는다"이고, 판정은 화면 내용이 아니라 도구나 명령의 결과로만 한다(2026-11-27 사용자 결정).

이 저장소는 공개 저장소이므로 허용 환경의 실제 목록은 저장소에 두지 않는다.

| 파일 | 위치 | 내용 |
|---|---|---|
| 예시 | `global/skills/result-capture/references/environments.example.md` (추적) | 항목 형식과 일반적인 예시만 |
| 실제 목록 | `~/.claude/result-capture.local.md` (추적 안 함, 머신별) | 사내 도구·주소를 포함한 허용 환경 |

- 항목 형식: 환경 이름, 판정 방법(호출할 도구나 명령과 기대 결과), 판정 실패 시 다시 찍는 방법.
- 실제 목록은 스킬 디렉터리 밖에 둔다. `sync-global.sh push`는 `DIRS`를 `rsync --delete`로 덮으므로 스킬 디렉터리 안에 두면 지워진다.
- 실제 목록 파일이 없거나, 어느 항목으로도 판정되지 않으면 찍지 않고 그 사실을 알린다.

### 5.6 동기화

- `scripts/sync-global.sh`의 `DIRS`에 `skills/result-capture`를 추가한다.
- 변경 후 `scripts/validate.sh`와 `scripts/sync-global.sh push`/`check`를 실행한다.

## 6. 미결 항목과 빌더에게 맡기는 것

사용자 확인이 필요한 미결 항목은 없다.

**빌더 판단 (Claude가 정한 안)**

- `layout.md`의 기존 "길이"·"채널별 렌더링" 표를 새 텍스트 예산 표·`visuals.md`와 어떻게 합칠지는 빌더가 정한다. 같은 규칙이 두 파일에 남지 않게 한다.

- 텍스트 예산 수치, 영상 상한(30초·10MB), 도식 노드 수 기준은 Claude가 정한 값이다. 시나리오 테스트에서 조정할 수 있다.
- 녹화 수단(`screencapture` 옵션, 화면 기록 권한)은 구현할 때 실제로 확인한다.
- 스킬 검증은 korean-docs 때와 같이 스킬 없는 기준선과 적용 결과를 비교하는 시나리오 테스트로 한다.
