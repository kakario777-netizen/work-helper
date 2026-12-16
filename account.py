"""링크 목록 → 계정(블로그·카페) 닉네임별 키워드 정리

입력 한 줄:  <링크> [병원명] 키워드   (병원명 칸은 없어도 됨)
등록 정보:  [{"addr": 블로그 주소/아이디 또는 카페 주소, "nick": 닉네임, "club": 카페 번호(자동)}]
"""
import re
import urllib.parse

import extractor
import rankcheck

LINE_RE = re.compile(r"(https?://\S+|(?:m\.)?(?:blog|cafe)\.naver\.com/\S+|naver\.me/\S+)\s*(?:\[[^\]]*\])?\s*(.*)$")


def parse_lines(text):
    """반환: [(링크, 키워드)]  링크 없는 줄은 건너뜀"""
    out = []
    for line in text.splitlines():
        m = LINE_RE.search(line.strip())
        if not m:
            continue
        url, kw = m.group(1).rstrip(".,)"), m.group(2).strip()
        if not re.match(r"https?://", url):
            url = "https://" + url
        out.append((url, kw))
    return out


def classify(url):
    """주소 → ("blog", 아이디) / ("cafe", (카페이름, 카페번호)) / (None, None)"""
    host = urllib.parse.urlparse(url).netloc.lower()
    if "blog.naver.com" in host:
        bid, _ = extractor._blog_ids(url)
        if not bid:
            parts = [p for p in urllib.parse.urlparse(url).path.split("/") if p]
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            bid = q.get("blogId", [None])[0] or (parts[0] if parts and not parts[0].endswith(".naver") else None)
        return ("blog", bid.lower()) if bid else (None, None)
    if "cafe.naver.com" in host:
        club, _, name = extractor._cafe_ids(url)
        if not name:
            parts = [p for p in urllib.parse.urlparse(url).path.split("/") if p]
            if parts and parts[0] not in ("ca-fe", "f-e", "ArticleRead.nhn", "ArticleList.nhn") and not parts[0].endswith(".nhn"):
                name = parts[0]
        return "cafe", ((name or "").lower() or None, str(club) if club else None)
    return None, None


def reg_key(addr):
    """등록한 주소 → ("blog", 아이디) / ("cafe", (이름, 번호))  — 블로그는 아이디만 적어도 됨"""
    a = addr.strip()
    if not a:
        return None, None
    if "naver.com" not in a and "/" not in a:
        return "blog", a.lower()
    if not re.match(r"https?://", a):
        a = "https://" + a
    return classify(a)


def cafe_club(name, get=None):
    """카페 이름 → 카페 번호 (카페 첫 화면에서 찾음)"""
    get = get or extractor._get
    page, _ = get(f"https://cafe.naver.com/{name}")
    m = re.search(r"g_sClubId\s*=\s*\"?(\d+)", page) or re.search(r"clubid=(\d+)", page) \
        or re.search(r'"cafeId"\s*:\s*(\d+)', page)
    return m.group(1) if m else None


def deep_classify(url, get=None):
    """주소만으로 모를 때 페이지 안에서 블로그 아이디·카페 이름/번호를 찾음"""
    get = get or extractor._get
    try:
        page, final = get(url)
    except Exception:
        return None, None
    kind, key = classify(final)
    if kind == "blog" or (kind == "cafe" and any(key)):
        return kind, key
    m = re.search(r"(?:og:url\"\s+content=\"|canonical\"\s+href=\")(https?://[^\"]+)", page)
    if m:
        kind, key = classify(m.group(1))
        if kind == "blog" or (kind == "cafe" and any(key)):
            return kind, key
    m = re.search(r"blogId=([\w-]+)", page)
    if m:
        return "blog", m.group(1).lower()
    club = re.search(r"g_sClubId\s*=\s*\"?(\d+)", page) or re.search(r"(?:clubid|cafeId)[\"=:\s]+(\d+)", page, re.I)
    name = re.search(r"cafe\.naver\.com/([A-Za-z0-9_-]{3,})(?:[/?\"])", page)
    if club or name:
        nm = name.group(1).lower() if name and name.group(1) not in ("ca-fe", "f-e") else None
        return "cafe", (nm, club.group(1) if club else None)
    return None, None


def group(text, regs, resolve=None, club_of=None, progress=None):
    """반환: (결과 글, 미등록 개수, 줄 수)
    regs 의 카페 항목에는 찾은 카페 번호를 "club" 으로 채워 둠(다음엔 다시 안 찾게)"""
    resolve = resolve or rankcheck.resolve
    club_of = club_of or cafe_club
    blogs, cafes = {}, []
    for r in regs:
        kind, key = reg_key(r.get("addr", ""))
        nick = (r.get("nick") or "").strip()
        if not kind or not nick:
            continue
        if kind == "blog":
            blogs[key] = nick
        else:
            name, club = key
            club = club or r.get("club")
            cafes.append([name, club, nick, r])
    rows = parse_lines(text)
    order, buckets = [], {}
    need_club = True
    for i, (url, kw) in enumerate(rows):
        if progress:
            progress(i, len(rows))
        real = resolve(url) if "naver.me/" in url else url
        kind, key = classify(real)
        if not kind or (kind == "cafe" and not any(key)):
            kind, key = deep_classify(real)
        label = None
        if kind == "blog":
            label = blogs.get(key) or f"(미등록 블로그) {key}"
        elif kind == "cafe":
            name, club = key
            hit = next((c for c in cafes if (name and c[0] == name) or (club and c[1] == club)), None)
            if not hit and club and need_club:   # 번호로만 왔으면 등록 카페들의 번호를 찾아 비교
                for c in cafes:
                    if not c[1] and c[0]:
                        try:
                            c[1] = club_of(c[0])
                        except Exception:
                            c[1] = None
                        if c[1]:
                            c[3]["club"] = c[1]
                need_club = False
                hit = next((c for c in cafes if c[1] == club), None)
            label = hit[2] if hit else f"(미등록 카페) {name or club}"
        else:
            label = f"(알 수 없는 링크) {url}"
        if label not in buckets:
            buckets[label] = []
            order.append(label)
        buckets[label].append(kw)
    known = [g for g in order if not g.startswith("(")]
    unknown = [g for g in order if g.startswith("(")]
    parts = []
    for g in known + unknown:
        parts.append(f"# {g}\n\n" + "\n".join(k for k in buckets[g]))
    return "\n\n".join(parts), sum(len(buckets[g]) for g in unknown), len(rows)
