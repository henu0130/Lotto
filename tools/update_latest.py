"""동행복권에서 최신 로또 6/45, 연금복권 720+ 회차 결과를 가져와
index.html 안의 데이터 블록(id="latest", id="latest720")을 교체한다.
한쪽이 실패해도 다른 쪽은 갱신하고, 둘 다 실패하면 오류로 끝난다.
사용: python3 -I tools/update_latest.py index.html"""
import json, re, sys, time, urllib.request

BASE = "https://www.dhlottery.co.kr"

def get(url, referer, tries=3):
    for i in range(tries):
        try:
            return _get(url, referer)
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))

def _get(url, referer):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json", "Referer": referer})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")

def latest_round(page):
    return max(int(x) for x in re.findall(r'<option value="(\d{3,5})"', page))

def lotto():
    ref = BASE + "/lt645/result"
    n = latest_round(get(ref, BASE + "/"))
    data = json.loads(get(f"{BASE}/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd={n}", ref))
    row = next(x for x in data["data"]["list"] if int(x["ltEpsd"]) == n)
    out = {
        "round": n, "date": row["ltRflYmd"],
        "nums": [int(row[f"tm{i}WnNo"]) for i in range(1, 7)],
        "bonus": int(row["bnsWnNo"]),
        "ranks": [{"n": int(row[f"rnk{i}WnNope"]), "amt": int(row[f"rnk{i}WnAmt"])} for i in range(1, 6)],
        "sales": int(row["rlvtEpsdSumNtslAmt"]),
    }
    assert len(set(out["nums"])) == 6 and all(1 <= v <= 45 for v in out["nums"] + [out["bonus"]])
    return out

def pension():
    ref = BASE + "/pt720/result"
    n = latest_round(get(ref, BASE + "/"))
    rows = json.loads(get(f"{BASE}/pt720/selectPstPt720Info.do?srchPsltEpsd={n}", ref))["data"]["result"]
    rows = [x for x in rows if int(x["psltEpsd"]) == n]
    first = next(x for x in rows if int(x["wnSqNo"]) == 1)
    bonus = next((x for x in rows if int(x["wnSqNo"]) == 21), None)
    out = {
        "round": n, "date": first["psltRflYmd"],
        "jo": int(first["wnBndNo"]), "num": str(first["wnRnkVl"]),
        "bonus": str(bonus["wnRnkVl"]) if bonus else None,
        "n1": int(first["wnTotalCnt"]), "nb": int(bonus["wnTotalCnt"]) if bonus else None,
    }
    assert 1 <= out["jo"] <= 5 and re.fullmatch(r"\d{6}", out["num"])
    assert out["bonus"] is None or re.fullmatch(r"\d{6}", out["bonus"])
    return out

def replace(html, block_id, data):
    pat = r'(<script type="application/json" id="%s">).*?(</script>)' % re.escape(block_id)
    new, k = re.subn(pat, lambda m: m.group(1) + json.dumps(data, ensure_ascii=False) + m.group(2), html, flags=re.S)
    assert k == 1, f"{block_id} block not found"
    return new

path = sys.argv[1]
html = open(path, encoding="utf-8").read()
ok = 0
for block_id, fn in (("latest", lotto), ("latest720", pension)):
    try:
        data = fn()
        html = replace(html, block_id, data)
        print(block_id, json.dumps(data, ensure_ascii=False))
        ok += 1
    except Exception as e:  # 한쪽 실패는 경고만 남긴다
        print(f"::warning::{block_id} 갱신 실패: {e!r}")
if not ok:
    sys.exit("둘 다 갱신 실패")
open(path, "w", encoding="utf-8").write(html)
