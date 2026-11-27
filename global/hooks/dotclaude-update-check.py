#!/usr/bin/env python3
"""SessionStart 훅: dotclaude의 global/ 변경이 ~/.claude에 반영되지 않았으면 알린다.

- clone 위치: DOTCLAUDE_REPO, 없으면 marketplace 설치본
- 원격 확인: FETCH_INTERVAL마다 한 번 `git fetch`(FETCH_TIMEOUT초 제한). 원격 main에
  global/ 변경이 있으면 pull 후 push를 안내
- 로컬 확인: `scripts/sync-global.sh check`가 차이를 보고하면 sync를 안내
- 플러그인 갱신은 marketplace auto-update가 맡으므로 global/ 밖의 변경은 알리지 않는다
- 어떤 예외에도 exit 0(fail-open)
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

FETCH_INTERVAL = 20 * 3600
FETCH_TIMEOUT = 5
CLAUDE_DIR = Path(os.environ.get("CLAUDE_DIR", Path.home() / ".claude"))
STAMP = CLAUDE_DIR / ".dotclaude-fetch-stamp"
DEFAULT_REPO = CLAUDE_DIR / "plugins" / "marketplaces" / "ahngbeom-dotclaude"


def git(repo, *args, timeout=FETCH_TIMEOUT):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          text=True, timeout=timeout, env=env)


def fetch_due():
    try:
        return time.time() - float(STAMP.read_text().strip()) >= FETCH_INTERVAL
    except (OSError, ValueError):
        return True


def upstream_global_commits(repo):
    if fetch_due():
        try:
            git(repo, "fetch", "-q", "origin")
        except subprocess.TimeoutExpired:
            pass
        STAMP.write_text(str(time.time()))
    branch = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").stdout.strip() or "origin/main"
    out = git(repo, "rev-list", "--count", f"HEAD..{branch}", "--", "global").stdout.strip()
    return int(out) if out.isdigit() else 0


def drifted(repo):
    proc = subprocess.run(["bash", "scripts/sync-global.sh", "check"], cwd=repo,
                          capture_output=True, text=True, timeout=FETCH_TIMEOUT)
    return proc.returncode != 0


def main():
    repo = Path(os.environ.get("DOTCLAUDE_REPO") or DEFAULT_REPO).expanduser()
    if not (repo / "scripts" / "sync-global.sh").is_file() or git(repo, "rev-parse", "--git-dir").returncode:
        return
    behind = upstream_global_commits(repo)
    if behind:
        msg = (f"dotclaude: 원격에 global/ 변경 커밋 {behind}개가 있습니다. "
               f"`cd {repo} && git pull --ff-only && scripts/sync-global.sh push`로 반영하세요.")
    elif drifted(repo):
        msg = (f"dotclaude: {repo}/global 과 ~/.claude 가 다릅니다. "
               "`scripts/sync-global.sh check`로 확인한 뒤 push(저장소→~/.claude) 또는 pull로 맞추세요.")
    else:
        return
    print(json.dumps({
        "systemMessage": msg,
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg},
    }, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
