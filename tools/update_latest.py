"""동행복권에서 최신 로또 6/45 회차 결과를 가져와 index.html 안의 LATEST 데이터 블록을 교체한다.
사용: python3 -I update_latest.py /mnt/project-files/lotto/index.html"""
import json, re, sys, urllib.request

BASE = "https://www.dhlottery.co.kr"
UA = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest",
      "Accept": "application/json", "Referer": BASE + "/lt645/result"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8")

page = get(BASE + "/lt645/result")
latest = max(int(x) for x in re.findall(r'<option value="(\d{3,5})"', page))
data = json.loads(get(f"{BASE}/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd={latest}"))
row = next(x for x in data["data"]["list"] if int(x["ltEpsd"]) == latest)
out = {
    "round": latest,
    "date": row["ltRflYmd"],
    "nums": [int(row[f"tm{i}WnNo"]) for i in range(1, 7)],
    "bonus": int(row["bnsWnNo"]),
    "ranks": [{"n": int(row[f"rnk{i}WnNope"]), "amt": int(row[f"rnk{i}WnAmt"])} for i in range(1, 6)],
    "sales": int(row["rlvtEpsdSumNtslAmt"]),
}
assert len(set(out["nums"])) == 6 and all(1 <= n <= 45 for n in out["nums"] + [out["bonus"]])
path = sys.argv[1]
html = open(path, encoding="utf-8").read()
new, k = re.subn(r'(<script type="application/json" id="latest">).*?(</script>)',
                 lambda m: m.group(1) + json.dumps(out, ensure_ascii=False) + m.group(2), html, flags=re.S)
assert k == 1, "LATEST block not found"
open(path, "w", encoding="utf-8").write(new)
print(json.dumps(out, ensure_ascii=False))
