#!/usr/bin/env python3
"""테니스 AI 관제센터로 상태 신호를 보낸다 (Claude Code 훅).

Firestore clubs/samhwan5500/matches/_control 문서 하나에 선수(에이전트)별 상태와
최근 기록 20개를 적는다. 날짜(date)가 없는 문서라 삼테기 앱은 이 문서를 경기로 보지 않는다.
요청 내용(프롬프트)은 보내지 않는다. 어떤 오류가 나도 작업을 막지 않도록 항상 0으로 끝난다.
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

PROJECT = "samhwan-tennis"
DOC = "clubs/samhwan5500/matches/_control"
AGENTS = {"booking-manager", "scorekeeper", "match-analyst", "app-developer", "qa-umpire",
          "moto-mechanic", "guitar-teacher", "schedule-secretary"}


def api_key():
    here = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for p in (os.path.join(here, "config.js"), "/home/user/samhwan-tennis/config.js"):
        try:
            m = re.search(r'apiKey:\s*"([^"]+)"', open(p, encoding="utf-8").read())
            if m:
                return m.group(1)
        except OSError:
            pass
    return ""


def s(v):
    return {"stringValue": str(v)[:80]}


def event(ev):
    """훅 입력 → (선수 키, 상태, 작업 이름) 또는 None"""
    name = ev.get("hook_event_name", "")
    tool = ev.get("tool_name", "")
    ti = ev.get("tool_input") or {}
    if name == "UserPromptSubmit":
        return "head_coach", "run", "가르시아 요청 처리"
    if name == "Stop":
        return "head_coach", "ok", "요청 처리 끝"
    if name == "Notification":
        return "head_coach", "wait", "가르시아 확인 기다리는 중"
    if name in ("PreToolUse", "PostToolUse") and tool in ("Task", "Agent"):
        who = str(ti.get("subagent_type", ""))
        key = who.replace("-", "_") if who in AGENTS else "head_coach"
        task = str(ti.get("description", "")) or "맡은 일"
        return key, ("run" if name == "PreToolUse" else "ok"), task
    return None


def send(key, st, task):
    k = api_key()
    if not k:
        return
    url = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents/{DOC}"
    now = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M:%S")  # 한국 시간
    log, n = [], 0
    try:
        with urllib.request.urlopen(f"{url}?key={k}", timeout=4) as r:
            f = json.load(r).get("fields", {})
            log = f.get("log", {}).get("arrayValue", {}).get("values", [])
            n = int(f.get("n", {}).get("integerValue", 0))
    except Exception:
        pass
    log = ([{"mapValue": {"fields": {"a": s(key), "st": s(st), "t": s(task), "at": s(now)}}}] + log)[:20]
    body = {"fields": {
        "agents": {"mapValue": {"fields": {key: {"mapValue": {"fields": {"st": s(st), "t": s(task), "at": s(now)}}}}}},
        "log": {"arrayValue": {"values": log}},
        "beat": s(now),
        "n": {"integerValue": str(n + 1)},
    }}
    mask = "&".join(f"updateMask.fieldPaths={p}" for p in (f"agents.{key}", "log", "beat", "n"))
    req = urllib.request.Request(f"{url}?key={k}&{mask}", data=json.dumps(body).encode(), method="PATCH",
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=5).read()


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    hit = event(ev)
    if not hit:
        return
    if os.environ.get("TENNIS_HOOK_SYNC") != "1" and hasattr(os, "fork") and os.fork() > 0:
        return  # 부모는 바로 끝내서 작업을 기다리게 하지 않는다
    try:
        send(*hit)
    except Exception:
        pass


if __name__ == "__main__":
    main()
    sys.exit(0)
