"""ID 검사 공통 로직 — DB 없이 파일만 읽는다.

기능 ID(F-…) · 테스트 ID(T-…)가 `notes/FEATURE_MAP.md` · `notes/keep-*.md` · 테스트 주석 사이에서
형식 · 중복 · 연결이 맞는지 본다. 함수는 사람이 읽을 문장의 목록을 돌려주고, 비어 있으면 통과다.
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
MAP_PATH = BASE / "notes" / "FEATURE_MAP.md"
APPS = ("catalog", "reservations")

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
F_RE = re.compile(rf"F-(?:{DOMAINS})-\d{{3}}")
T_RE = re.compile(rf"T-(?:{DOMAINS})-\d{{3}}-(?:FUNC|REG|INT|PERF)-\d{{3}}")
TOKEN_RE = re.compile(r"(?<![A-Za-z0-9-])[FT]-[A-Za-z0-9-]+")
KEEP_LINE_RE = re.compile(r"^\s*-\s*(?:★\s*)?(F-[A-Za-z0-9-]+)")
TEST_ENTRY_RE = re.compile(r"^`?(T-[A-Za-z0-9-]+)`?\s*→\s*`?(\w+)`?$")
DEF_RE = re.compile(r"^\s*def (test_\w+)\(")

# 픽업 도메인은 reservations 앱, 나머지는 catalog 앱의 테스트를 가리킨다.
APP_OF_DOMAIN = {"PICKUP": "reservations"}


def _rel(path):
    return Path(path).resolve().relative_to(BASE).as_posix()


def _domain(test_id):
    parts = test_id.split("-")
    return parts[1] if len(parts) > 1 else ""


def _app_of(test_id):
    return APP_OF_DOMAIN.get(_domain(test_id), "catalog")


# ---------------------------------------------------------------- 읽기


def read_map():
    """매핑을 읽는다 → (행 목록, 지운 ID 목록).

    행 = {"line", "feature", "tests": [{"id", "name", "raw"}]}, 지운 ID = [(줄, 토막)].
    """
    rows, removed = [], []
    in_removed = False
    for no, line in enumerate(MAP_PATH.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            in_removed = line.strip() == "## 지운 ID"
            continue
        if in_removed:
            removed += [(no, t) for t in TOKEN_RE.findall(line)]
            continue
        if not line.startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        tests = []
        if len(cells) > 3:
            for piece in cells[3].split("<br>"):
                piece = piece.strip()
                if not piece:
                    continue
                found = TEST_ENTRY_RE.match(piece)
                tests.append(
                    {"id": found.group(1), "name": found.group(2), "raw": piece}
                    if found
                    else {"id": None, "name": None, "raw": piece}
                )
        rows.append({"line": no, "feature": cells[0].strip("`"), "tests": tests})
    return rows, removed


def read_keep():
    """keep-*.md 줄 앞의 기능 ID → [(파일, 줄, ID)]."""
    found = []
    for path in sorted((BASE / "notes").glob("keep-*.md")):
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            hit = KEEP_LINE_RE.match(line)
            if hit:
                found.append((_rel(path), no, hit.group(1)))
    return found


def read_tests(apps=APPS):
    """각 앱 tests 폴더의 테스트 함수 → {"app", "file", "line", "name", "ids"} 목록.

    ids = def 바로 위에 붙은 주석 줄들에서 찾은 F-/T- 토막.
    """
    funcs = []
    for app in apps:
        for path in sorted((BASE / app / "tests").glob("test_*.py")):
            lines = path.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                hit = DEF_RE.match(line)
                if not hit:
                    continue
                ids, j = [], i - 1
                while j >= 0 and lines[j].lstrip().startswith("#"):
                    ids += TOKEN_RE.findall(lines[j])
                    j -= 1
                funcs.append(
                    {
                        "app": app,
                        "file": _rel(path),
                        "line": i + 1,
                        "name": hit.group(1),
                        "ids": ids,
                    }
                )
    return funcs


# ---------------------------------------------------------------- 검사


def _check_token(where, token, problems):
    if token.startswith("F-"):
        if not F_RE.fullmatch(token):
            problems.append(f"{where} — 기능 ID 형식이 아니다: {token} (F-도메인-세 자리 번호)")
    elif not T_RE.fullmatch(token):
        problems.append(f"{where} — 테스트 ID 형식이 아니다: {token} (T-도메인-세 자리 번호-FUNC|REG|INT|PERF-세 자리 번호)")


def format_problems():
    problems = []
    rows, removed = read_map()
    map_rel = _rel(MAP_PATH)

    for row in rows:
        where = f"{map_rel}:{row['line']}"
        _check_token(where, row["feature"], problems)
        feature_ok = F_RE.fullmatch(row["feature"])
        for t in row["tests"]:
            if t["id"] is None:
                problems.append(f"{where} — 테스트 칸 형식이 아니다: 「{t['raw']}」 (T-ID → 테스트 이름)")
                continue
            _check_token(where, t["id"], problems)
            if feature_ok and T_RE.fullmatch(t["id"]):
                want = row["feature"].replace("F-", "T-", 1)
                if not t["id"].startswith(want + "-"):
                    problems.append(f"{where} — {t['id']}는 이 행의 기능 {row['feature']}의 테스트 ID가 아니다 ({want}-…이어야 한다)")

    for no, token in removed:
        _check_token(f"{map_rel}:{no}", token, problems)

    for file, no, token in read_keep():
        _check_token(f"{file}:{no}", token, problems)

    for fn in read_tests():
        for token in fn["ids"]:
            _check_token(f"{fn['file']}:{fn['line']}", token, problems)
    return problems


def duplicate_problems():
    problems = []
    rows, removed = read_map()
    map_rel = _rel(MAP_PATH)

    seen = {}
    for row in rows:
        if row["feature"] in seen:
            problems.append(f"{map_rel}:{row['line']} — 기능 ID {row['feature']}가 {seen[row['feature']]}줄에도 있다")
        else:
            seen[row["feature"]] = row["line"]

    seen = {}
    for row in rows:
        for t in row["tests"]:
            if t["id"] is None:
                continue
            if t["id"] in seen:
                problems.append(f"{map_rel}:{row['line']} — 테스트 ID {t['id']}가 {seen[t['id']]}줄에도 있다")
            else:
                seen[t["id"]] = row["line"]

    seen = {}
    for fn in read_tests():
        for token in fn["ids"]:
            if not token.startswith("T-"):
                continue
            where = f"{fn['file']}:{fn['line']}"
            if token in seen:
                problems.append(f"{where} — 테스트 ID {token}가 {seen[token]}에도 있다")
            else:
                seen[token] = where

    seen = {}
    for file, no, token in read_keep():
        if token in seen:
            problems.append(f"{file}:{no} — 기능 ID {token}가 {seen[token]}에도 있다")
        else:
            seen[token] = f"{file}:{no}"

    gone = {token for _, token in removed}
    if gone:
        for row in rows:
            if row["feature"] in gone:
                problems.append(f"{map_rel}:{row['line']} — 지운 ID {row['feature']}를 다시 썼다")
            for t in row["tests"]:
                if t["id"] in gone:
                    problems.append(f"{map_rel}:{row['line']} — 지운 ID {t['id']}를 다시 썼다")
        for file, no, token in read_keep():
            if token in gone:
                problems.append(f"{file}:{no} — 지운 ID {token}를 다시 썼다")
        for fn in read_tests():
            for token in fn["ids"]:
                if token in gone:
                    problems.append(f"{fn['file']}:{fn['line']} — 지운 ID {token}를 다시 썼다")
    return problems


def mapping_problems(app):
    """매핑 ↔ 그 앱 테스트 주석이 맞는지 본다."""
    problems = []
    rows, _ = read_map()
    map_rel = _rel(MAP_PATH)
    funcs = read_tests((app,))
    by_name = {}
    for fn in funcs:
        by_name.setdefault(fn["name"], []).append(fn)

    mapped = {}  # T-ID → (행, 테스트 이름)
    for row in rows:
        for t in row["tests"]:
            if t["id"] is not None:
                mapped[t["id"]] = (row, t["name"])

    # 매핑 → 테스트
    for row in rows:
        for t in row["tests"]:
            if t["id"] is None or _app_of(t["id"]) != app:
                continue
            where = f"{map_rel}:{row['line']}"
            found = by_name.get(t["name"], [])
            if len(found) != 1:
                problems.append(f"{where} — {t['id']}의 테스트 {t['name']}가 {app}/tests에 {len(found)}개 있다 (정확히 1개여야 한다)")
                continue
            fn = found[0]
            where_fn = f"{fn['file']}:{fn['line']}"
            if not fn["ids"]:
                if Path(fn["file"]).name.startswith("test_1_"):
                    continue  # 문제 1 테스트는 baseline-1 뒤로 고치지 않아 면제
                problems.append(f"{where_fn} — {t['name']} 주석에 ID 없음 ({row['feature']} · {t['id']}를 적어야 한다)")
                continue
            for need in (row["feature"], t["id"]):
                if need not in fn["ids"]:
                    problems.append(f"{where_fn} — {t['name']} 주석에 {need}가 없다 (주석의 ID: {' · '.join(fn['ids'])})")

    # 테스트 주석 → 매핑
    for fn in funcs:
        where_fn = f"{fn['file']}:{fn['line']}"
        for token in fn["ids"]:
            if not token.startswith("T-"):
                continue
            if token not in mapped:
                problems.append(f"{where_fn} — 주석의 {token}가 매핑에 없다 ({fn['name']})")
            elif mapped[token][1] != fn["name"]:
                problems.append(f"{where_fn} — 주석의 {token}는 매핑에서 {mapped[token][1]}인데 이 테스트는 {fn['name']}다")
    return problems
