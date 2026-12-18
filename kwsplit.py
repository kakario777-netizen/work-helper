"""키워드 쪼개기 — '분당성형외과 분당쌍수' 처럼 한 줄에 키워드가 여러 개면 나눔

판단 순서 (위에서 걸리면 끝)
 1. 띄어쓰기 없음                          → 그대로 하나
 2. 전에 직접 정해 준 적 있는 줄             → 그때 정한 대로
 3. 영어·숫자 낱말이 섞임 (강남임플란트 kakario) → 붙은 그대로 하나
 4. 문장 (머리를 조금 다듬고 돌아왔어요)      → 그대로 하나
 5. 쌓인 키워드에 줄 전체가 있음              → 하나
 6. 낱말이 모두 쌓인 키워드 / 모두 4글자 이상  → 낱말마다 나눔 (부산라식 서면라식 …)
 7. 두 낱말 중 하나가 짧음 (강남 임플란트)     → 하나
 8. 그 밖 (강남 예시 치과 임플란트)           → 물어봄
"""
import re

MAX_DICT = 5000
SENT_END = ("요", "다", "죠", "까", "니다", "는데", "지만", "네요", "어서", "아서", "하고", "해서", "였어", "했어", "인데")
PUNCT = re.compile(r"[?!.,~…·:;\"'()\[\]]")
ASCII_WORD = re.compile(r"^[A-Za-z0-9_.\-]+$")


def norm(s):
    return re.sub(r"\s+", " ", s.strip())


def is_sentence(tokens, phrase):
    if PUNCT.search(phrase):
        return True
    if len(tokens) >= 5:
        return True
    ends = sum(1 for t in tokens if t.endswith(SENT_END) and len(t) >= 2)
    return ends >= 1 and len(tokens) >= 3


def decide(phrase, known, rules):
    """반환: ("one"|"split"|"ask", [키워드...])"""
    p = norm(phrase)
    tokens = p.split(" ")
    if len(tokens) <= 1:
        return "one", [p] if p else []
    if p in rules:
        return "rule", list(rules[p])
    if any(ASCII_WORD.match(t) for t in tokens):
        return "one", [p]
    if is_sentence(tokens, p):
        return "one", [p]
    if p in known or p.replace(" ", "") in known:
        return "one", [p]
    if all(t in known for t in tokens):
        return "split", tokens
    if all(len(t) >= 4 for t in tokens):
        return "split", tokens
    short = [t for t in tokens if len(t) <= 3 and t not in known]
    if len(tokens) == 2 and short:
        return "one", [p]
    return "ask", [p]


def parse_answer(text):
    """팝업에 적은 '강남 예시치과 / 임플란트' → ['강남 예시치과', '임플란트']"""
    return [norm(x) for x in re.split(r"[/|\n]", text) if norm(x)]


def learn(settings, keywords):
    """나눠진 키워드를 쌓아 둠 (다음 판단에 씀)"""
    d = settings.setdefault("kw_dict", [])
    have = set(d)
    for k in keywords:
        k = norm(k)
        if k and k not in have and len(k) <= 30 and not is_sentence(k.split(" "), k):
            d.append(k)
            have.add(k)
    if len(d) > MAX_DICT:
        del d[:len(d) - MAX_DICT]


def known_set(settings, extra=()):
    """쌓인 키워드 + 이미지 생성 칸에 넣어 둔 키워드 목록 + 원고 추출 키워드"""
    s = set(settings.get("kw_dict", []))
    for row in settings.get("ex_bulk", []) or []:
        kw = row.get("kw") if isinstance(row, dict) else (row[0] if row else "")
        if kw:
            s.add(norm(kw))
    s.update(norm(k) for k in extra if k and k.strip())
    return s


def library_keywords(root):
    """이미지 생성 칸마다 넣어 둔 키워드 목록(_정보.json)"""
    import json
    import os
    out = []
    if not root or not os.path.isdir(root):
        return out
    for dp, dns, fns in os.walk(root):
        if dp.count(os.sep) - root.count(os.sep) > 3:
            dns[:] = []
            continue
        if "_정보.json" in fns:
            try:
                with open(os.path.join(dp, "_정보.json"), encoding="utf-8") as f:
                    m = json.load(f)
                for key in ("keywords", "raw_keywords"):
                    for k in m.get(key, []) or []:
                        if isinstance(k, str):
                            out.append(k)
                        elif isinstance(k, (list, tuple)) and k:
                            out.append(str(k[0]))
                        elif isinstance(k, dict) and k.get("kw"):
                            out.append(k["kw"])
            except Exception:
                pass
    return out


def split_pairs(pairs, known, rules):
    """[(키워드 줄, 링크)] → (나눈 결과 [(키워드, 링크)] 자리표, 물어볼 줄 목록)
    물어볼 줄은 결과에 None 으로 자리만 잡아 둠"""
    plan, asks = [], []
    batch = set(known)
    for kw, _ in pairs:              # 같은 목록 안에 한 낱말로 나온 키워드도 아는 키워드로
        if kw and " " not in kw.strip():
            batch.add(kw.strip())
    for kw, url in pairs:
        how, kws = decide(kw, batch, rules)
        if how == "ask":
            p = norm(kw)
            if p not in asks:
                asks.append(p)
            plan.append((p, url, None))
        else:
            plan.append((kw, url, kws))
    return plan, asks


def finish(plan, answers):
    """answers: {줄: [키워드...]} → '키워드<탭>링크' 줄들"""
    out = []
    for kw, url, kws in plan:
        for k in (kws if kws is not None else answers.get(kw, [kw])):
            out.append(f"{k}\t{url}")
    return out
