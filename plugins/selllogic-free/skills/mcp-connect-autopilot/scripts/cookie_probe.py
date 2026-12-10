"""포트별 크롬에 노션·claude.ai·구글 로그인 쿠키가 있는지 이름만 본다(값은 출력 안 함)."""
import json, sys, urllib.request
import websocket

sys.stdout.reconfigure(encoding="utf-8")
WANT = {
    "notion": ("notion.so", "token_v2"),
    "claude": ("claude.ai", "sessionKey"),
    "google": ("google.com", "SID"),
}
for port in sys.argv[1:]:
    try:
        ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=5))
        ws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=15, suppress_origin=True)
        ws.send(json.dumps({"id": 1, "method": "Storage.getCookies"}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == 1:
                break
        ws.close()
        cookies = r.get("result", {}).get("cookies", [])
        found = [k for k, (dom, name) in WANT.items()
                 if any(c["domain"].lstrip(".").endswith(dom) and c["name"] == name for c in cookies)]
        print(port, found)
    except Exception as e:
        print(port, "오류", type(e).__name__, e)
