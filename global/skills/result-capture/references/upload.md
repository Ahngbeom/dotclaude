# 채널별 업로드

캡처와 도식 PNG가 함께 쓴다. 캡처는 사용자 승인 뒤에만 올리고, 도식 PNG는 본문 게시 승인에 포함한다.

| 채널 | 방법 |
|---|---|
| Jira | Atlassian MCP `uploadAttachmentToJiraIssue`(`executeWrite`) 1단계로 `fileId`를 받고, 본문에 넣으려면 그 `fileId`를 `addOrEditJiraIssueComment`·`editJiraIssue`의 `inlineFileId`로 넘긴다. 본문에 넣은 파일은 2단계 첨부를 다시 하지 않는다 |
| Confluence | Atlassian MCP `createConfluenceAttachment`(`executeWrite`)가 돌려준 로컬 업로드 명령을 실행한다 |
| GitLab MR | `glab api --method POST projects/:id/uploads -F file=@<path>` 응답의 `markdown` 값을 본문에 넣는다 |
| Artifact | Artifact 도구에 `asset: true`로 업로드하고 결과 `url`을 페이지에서 참조한다 |
| GitHub PR | 업로드하지 않는다. Artifact에 올려 링크하거나 생략한다 |

- 이름을 모르는 Atlassian 작업은 `discover`로 찾고, 찾은 이름만 쓴다.
- 업로드 뒤 본문에서 이미지가 보이는지 다시 읽어 확인한다.
