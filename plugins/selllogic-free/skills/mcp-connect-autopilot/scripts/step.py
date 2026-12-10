"""raw CDP 단계 도구(Playwright 없이 이미 떠 있는 크롬에 붙는다).

py step.py <port> tabs                      탭 목록
py step.py <port> new <url>                 새 탭(주소 전체를 퍼센트 인코딩해 PUT, & 에서 안 잘림)
py step.py <port> text <주소조각>            주소 + 본문 글자 3000자
py step.py <port> shot <주소조각> <png>      캡처(장치 픽셀)
py step.py <port> click <주소조각> <글자>    button·a·role 요소 중 글자가 정확히 같은 마지막 것을 실마우스
py step.py <port> clicktext <주소조각> <글자> 글자 노드의 부모를 실마우스(구글 계정 선택·동의 화면용)
py step.py <port> xy <주소조각> <x> <y>      캡처 좌표(장치 픽셀)를 devicePixelRatio 로 나눠 실마우스
py step.py <port> fill <주소조각> <css> <값> 칸을 실마우스로 누른 뒤 Input.insertText
py step.py <port> key <주소조각> Enter
주소조각에 맞는 탭이 정확히 1개가 아니면 멈춘다(엉뚱한 탭을 누르지 않게)."""
import base64, json, sys, time, urllib.parse, urllib.request
import websocket

sys.stdout.reconfigure(encoding="utf-8")
port, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
B = f"http://127.0.0.1:{port}"


def tabs():
    return [t for t in json.load(urllib.request.urlopen(B + "/json", timeout=10)) if t["type"] == "page"]


def find(frag):
    m = [t for t in tabs() if frag in t["url"]]
    if len(m) != 1:
        sys.exit(f"탭 {len(m)}개: {frag}")
    return m[0]


class Tab:
    def __init__(self, t):
        urllib.request.urlopen(urllib.request.Request(B + "/json/activate/" + t["id"]), timeout=10)
        self.ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=30, suppress_origin=True)
        self.i = 0

    def call(self, method, **params):
        self.i += 1
        self.ws.send(json.dumps({"id": self.i, "method": method, "params": params}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.i:
                if "error" in r:
                    raise RuntimeError(r["error"])
                return r.get("result", {})

    def ev(self, js):
        r = self.call("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"])
        return r["result"].get("value")

    def mouse(self, x, y):
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=t, x=x, y=y, button="left", clickCount=1)


if cmd == "tabs":
    for t in tabs():
        print(t["id"][:8], t["url"][:150], "|", t["title"][:60])
elif cmd == "new":
    url = args[0]
    req = urllib.request.Request(B + "/json/new?" + urllib.parse.quote(url, safe=""), method="PUT")
    t = json.load(urllib.request.urlopen(req, timeout=15))
    print("opened", t["id"][:8])
else:
    tab = Tab(find(args[0]))
    if cmd == "text":
        print(tab.ev("location.href"))
        print(tab.ev("document.body ? document.body.innerText.slice(0, 3000) : ''"))
    elif cmd == "shot":
        d = tab.call("Page.captureScreenshot", format="png")["data"]
        open(args[1], "wb").write(base64.b64decode(d))
        print("saved", args[1])
    elif cmd == "click":
        want = args[1]
        js = """(()=>{const w=%s;const els=[...document.querySelectorAll('button,a,[role=button],[role=option],[role=link],li,label,div[tabindex],span')];
        const hit=els.filter(e=>e.innerText&&e.innerText.trim()===w&&e.getClientRects().length);
        if(!hit.length) return null; const e=hit[hit.length-1]; e.scrollIntoView({block:'center'});
        const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2, hit.length];})()""" % json.dumps(want)
        p = tab.ev(js)
        if not p:
            sys.exit("못 찾음: " + want)
        tab.mouse(p[0], p[1])
        print("clicked", want, p)
    elif cmd == "clicktext":
        want = args[1]
        js = """(()=>{const w=%s;const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,hit=[];
        while(n=tw.nextNode()){if(n.nodeValue.trim()===w&&n.parentElement.getClientRects().length)hit.push(n.parentElement);}
        if(!hit.length) return null; const e=hit[0]; e.scrollIntoView({block:'center'});
        const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2, hit.length];})()""" % json.dumps(want)
        p = tab.ev(js)
        if not p:
            sys.exit("못 찾음: " + want)
        tab.mouse(p[0], p[1])
        print("clicked", want, p)
    elif cmd == "xy":
        dpr = tab.ev("devicePixelRatio")
        x, y = float(args[1]) / dpr, float(args[2]) / dpr
        print("element:", tab.ev(f"(()=>{{const e=document.elementFromPoint({x},{y});return e?e.innerText.slice(0,40):null}})()"))
        tab.mouse(x, y)
        print("clicked xy", x, y)
    elif cmd == "fill":
        sel, val = args[1], args[2]
        p = tab.ev("""(()=>{const e=document.querySelector(%s); if(!e) return null; e.scrollIntoView({block:'center'});
        const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()""" % json.dumps(sel))
        if not p:
            sys.exit("칸 없음: " + sel)
        tab.mouse(p[0], p[1])
        time.sleep(0.3)
        tab.call("Input.insertText", text=val)
        print("filled", sel, len(val))
    elif cmd == "key":
        k = args[1]
        code = {"Enter": 13}[k]
        for t in ("keyDown", "keyUp"):
            tab.call("Input.dispatchKeyEvent", type=t, key=k, code=k, windowsVirtualKeyCode=code)
        print("key", k)
