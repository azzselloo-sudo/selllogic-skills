---
name: mcp-connect-autopilot
description: Claude Code 의 MCP·커넥터 연결(노션·Gmail·구글 드라이브·구글 캘린더 등)을 사람이 브라우저를 열고 클릭하지 않고 Claude 가 끝내게 하는 절차. 로그인해 둔 크롬 프로필을 디버깅 포트로 띄워 두고, 승인 화면을 그 크롬에서 열어 실제 마우스와 같은 이벤트로 누른다. 윈도우에서는 크롬을 숨은 데스크톱에 띄워 화면에 창이 안 뜬다. "노션 연결해줘", "구글메일·드라이브·캘린더 연결해줘", "MCP 연결", "커넥터 연결", "Needs authentication", "/mcp 인증", "브라우저 열기 귀찮아 직접 해줘", "창 띄우지 말고 연결" 요청 시 사용.
---

# MCP·커넥터 연결을 사람 손 없이 끝내기

보통은 Claude Code 가 승인 주소를 주면 사람이 브라우저에 붙여 넣고, 로그인하고, '허용'을 누른다. 이 스킬은 그 클릭을 Claude 가 대신한다.

## 0. 무엇이 다른가

| 단계 | 보통 방식 | 이 스킬 |
|---|---|---|
| 승인 주소 열기 | 사람이 복사해 자기 브라우저에 붙임 | 그 서비스에 **이미 로그인된 크롬 프로필**을 디버깅 포트(CDP)로 띄워 두고, Claude 가 거기에 주소를 연다 |
| 로그인 | 아이디·비번·메일 코드 직접 입력 | 프로필에 남은 로그인 세션을 그대로 쓴다. 없으면 메일 코드·로그인 링크를 Gmail API 로 읽는다 |
| 버튼 | 사람 마우스 | CDP `Input.dispatchMouseEvent`. 구글 계정·동의 화면은 JS `click()` 을 무시하지만 이 이벤트는 받는다 |
| 창 | 화면에 브라우저가 뜸 | 윈도우의 **숨은 데스크톱**(CreateDesktop)에 크롬을 띄운다. 화면·작업표시줄엔 안 보이지만 그리기·캡처·클릭은 정상 |
| 콜백 | '연결할 수 없음' 화면 주소를 복사해 붙여 넣기 | 승인 뒤 `http://localhost:<포트>/callback` 으로 돌아오는데, 같은 PC 에서 Claude Code 가 그 포트를 기다리고 있어 자동으로 끝난다 |
| 구글 커넥터 | Claude Code 설정에서 찾다 못 찾음 | Gmail·드라이브·캘린더는 **claude.ai 계정의 커넥터**라 claude.ai 웹에서 켠다. Claude Code 는 같은 계정이면 새 세션에서 받아 온다 |

## 1. 한 번만 준비

1. 서비스별 전용 크롬 프로필을 만들고 사람이 한 번 로그인해 둔다(캡차·2단계는 사람 몫)
   - `py scripts/hidden_chrome.py 9301 C:\chrome-profiles\notion --visible` → 뜬 창에서 notion.so 로그인 → 창 닫기
   - 구글(=claude.ai 커넥터용) 프로필도 같은 방법(`9302`, 구글 로그인)
2. 메일 로그인 링크를 자동으로 읽으려면 Gmail API 토큰(json)이 있어야 한다. 없으면 그 단계만 사람이 메일을 열어 링크를 누른다
3. 파이썬 패키지: `pip install websocket-client`(+ 메일 자동이면 `google-api-python-client google-auth`)

## 2. 연결할 때

먼저 `claude mcp list` 로 `Needs authentication` 인 서버와, 구글 서버가 아예 없는지 본다.

### 노션 MCP

| 순서 | 명령 |
|---|---|
| 1 | Claude 가 `mcp__notion__authenticate` 를 불러 승인 주소를 받는다 |
| 2 | `py scripts/hidden_chrome.py 9301 C:\chrome-profiles\notion` (숨은 데스크톱) |
| 3 | `py scripts/step.py 9301 new "<승인 주소>"` → `text install-integration` 으로 워크스페이스 이름 확인 → `click install-integration 계속하기` |
| 4 | `py scripts/step.py 9301 tabs` 에 `localhost:…/callback?code=` 가 보이면 끝. 노션 도구가 바로 들어온다. 확인 = `notion-get-self` |

노션 승인 화면은 언어 설정에 따라 '계속하기' 대신 'Continue'·'Allow access' 일 수 있다. `text` 로 먼저 읽고 그 글자로 누른다. 끝나면 콜백 탭을 닫는다(주소에 code 가 남는다).

### Gmail·구글 드라이브·구글 캘린더 (claude.ai 커넥터)

| 순서 | 명령 |
|---|---|
| 1 | `hidden_chrome.py 9302 <구글 프로필>` → `step.py 9302 new https://claude.ai/plugins` |
| 2 | claude.ai 가 로그아웃이면 '이메일로 계속하기': `date +%s > t0.txt` → `fill claude.ai "input[type=email]" <내 메일>` → `click claude.ai 이메일로 계속하기` → `py scripts/claude_magic_link.py 9302 <gmail 토큰.json> t0.txt`(링크는 출력하지 않고 새 탭으로 연다). 자동화 크롬의 'Google로 계속하기'는 캡차에 막히기 쉽다 |
| 3 | `clicktext claude.ai/plugins Gmail` → 상세 화면 `click plugins/id 연결` |
| 4 | 구글 화면: `clicktext accountchooser <내 메일>` → `clicktext oauth/id 계속` → 동의 화면 `consent` |
| 5 | 체크박스가 있으면 `clicktext consent "모두 선택"` **한 번** → `shot` 으로 전부 체크됐는지 확인 → `clicktext consent 계속` |
| 6 | 두 번째부터 'Google Workspace 연결' 창: 드라이브 묶음 `모두 연결`(드라이브·문서·시트·슬라이드), 캘린더 `로그인`. 각각 4~5 반복 |
| 7 | 전부 '연결됨' → '완료'. Claude Code 는 **새 세션**을 열어야 구글 도구가 보인다 |

## 3. 함정

- **'모두 선택'은 누를 때마다 뒤집힌다.** 두 번 누르면 전부 꺼진 채 계속 → access_denied. 누른 뒤 캡처로 확인
- 구글 계정 선택 칸은 `div` 라 버튼 목록에 안 잡힌다 → `clicktext`(글자 노드의 부모를 마우스로)
- `click` 은 글자가 같은 요소 중 마지막 것을 누른다. 모달 뒤 화면에 같은 글자('로그인' 등)가 깔려 있으면 빗나간다 → `shot` 으로 좌표를 보고 `xy`(캡처 픽셀을 `devicePixelRatio` 로 나눠 누른다)
- 주소 조각에 맞는 탭이 정확히 1개일 때만 조작한다(다른 작업 탭을 누르지 않게). 탭을 닫을 땐 내가 연 id 만, 그 크롬의 마지막 탭은 닫지 않는다(크롬이 꺼진다)
- `/json/new?<주소>` 는 주소 전체를 퍼센트 인코딩해 **PUT** 으로 부른다. 인코딩하지 않으면 첫 `&` 에서 잘려 OAuth 파라미터가 사라진다
- 구글 화면 판정은 주소 **경로**로(`accountchooser`·`oauth/id`·`consent`). 쿼리에 돌아갈 주소가 들어 있어 `in url` 로 보면 오판한다
- 터미널(셸)에서 그냥 띄운 크롬은 그 명령이 끝날 때 같이 꺼질 수 있다. `hidden_chrome.py` 는 분리 프로세스로 띄운다
- 숨은 크롬에서 캡차·2단계가 나오면 사람이 볼 수 없다 → 그 프로필을 끄고 `--visible` 로 다시 띄워 사람이 처리한 뒤 숨은 쪽으로 돌아간다
- 회사·고객 소유 구글 계정을 처음 보는 PC 프로필로 로그인시키지 않는다. 계정 주인 폰에 보안 알림이 간다

## 4. 도구

| 파일 | 하는 일 |
|---|---|
| `scripts/hidden_chrome.py` | 크롬을 숨은 데스크톱(또는 `--visible`)에 디버깅 포트로 띄우기 |
| `scripts/step.py` | 떠 있는 크롬 탭에 붙어 열기·읽기·캡처·실마우스 클릭·입력 |
| `scripts/cookie_probe.py` | 포트별로 노션·claude.ai·구글 로그인 쿠키가 있는지(이름만, 값 출력 없음) |
| `scripts/claude_magic_link.py` | claude.ai 로그인 메일 링크를 Gmail API 로 찾아 크롬 새 탭으로 열기 |
