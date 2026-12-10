"""claude.ai '이메일로 계속하기' 뒤 온 로그인 링크를 Gmail API 로 찾아 CDP 크롬 새 탭으로 연다.
링크 값은 출력하지 않는다(로그인 토큰).

py claude_magic_link.py <port> <Gmail 토큰 json> <시작 epoch초 파일>
  시작 파일 = 로그인 메일을 요청하기 직전에 `date +%s > t0.txt` 로 적어 둔다(그 전 메일은 무시)
"""
import base64, json, re, sys, time, urllib.parse, urllib.request
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

sys.stdout.reconfigure(encoding="utf-8")
port, tok, t0_file = sys.argv[1], sys.argv[2], sys.argv[3]
t0 = int(open(t0_file).read().strip())
creds = Credentials.from_authorized_user_file(tok)
if not creds.valid:
    creds.refresh(Request())
g = build("gmail", "v1", credentials=creds, cache_discovery=False)


def body(p):
    out = []
    if p.get("body", {}).get("data"):
        out.append(base64.urlsafe_b64decode(p["body"]["data"]).decode("utf-8", "ignore"))
    for c in p.get("parts", []) or []:
        out.append(body(c))
    return "\n".join(out)


link = None
for _ in range(20):  # 최대 2분
    res = g.users().messages().list(userId="me", q="from:anthropic.com newer_than:1d", maxResults=5).execute()
    for m in res.get("messages", []):
        msg = g.users().messages().get(userId="me", id=m["id"], format="full").execute()
        if int(msg["internalDate"]) // 1000 < t0 - 5:
            continue
        links = re.findall(r"https://claude\.ai/magic-link[^\s\"'<>)]+", body(msg["payload"]))
        if links:
            link = links[0]
            break
    if link:
        break
    time.sleep(6)
if not link:
    sys.exit("로그인 링크 메일 없음(2분)")
req = urllib.request.Request(f"http://127.0.0.1:{port}/json/new?" + urllib.parse.quote(link, safe=""), method="PUT")
t = json.load(urllib.request.urlopen(req, timeout=15))
print("로그인 링크 탭 열림", t["id"][:8])
