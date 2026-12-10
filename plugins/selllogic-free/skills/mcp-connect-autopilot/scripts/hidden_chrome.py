"""크롬을 '숨은 윈도우 데스크톱'에 디버깅 포트를 열고 띄운다(윈도우 전용).

py hidden_chrome.py <port> <프로필 폴더> [--visible]

- 숨은 데스크톱(WinSta0\\ClaudeHidden)은 내 화면·작업표시줄에 안 보이지만, 크롬은 평범하게 그려져서
  CDP 캡처·마우스 이벤트·로그인이 모두 된다. 헤드리스(UA 에 HeadlessChrome)는 로그인이 막히니 쓰지 않는다.
- 처음 로그인(캡차·2단계)은 사람이 봐야 하니 --visible 로 띄워 로그인해 두고, 그 뒤엔 숨은 쪽으로 띄운다.
  떠 있는 창은 데스크톱 사이를 못 옮긴다 → 바꾸려면 크롬을 끄고 다시 띄운다.
- 이 스크립트는 크롬 포트가 열릴 때까지 기다렸다 끝난다(데스크톱 핸들을 너무 일찍 닫으면 크롬이 창 없이 멈춘다).
"""
import ctypes, json, subprocess, sys, time, urllib.request
from ctypes import wintypes as W

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
DESKTOP = "ClaudeHidden"
# 가려진 창에서도 JS 가 멈추지 않게 하는 플래그 4종
FLAGS = ["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
         "--disable-background-timer-throttling", "--disable-features=CalculateNativeWinOcclusion"]


def alive(port):
    try:
        return json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=3))["Browser"]
    except Exception:
        return None


def spawn_hidden(args):
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    u32.CreateDesktopW.restype = W.HANDLE
    hd = u32.CreateDesktopW(DESKTOP, None, None, 0, 0x10000000, None)  # GENERIC_ALL, 있으면 연다
    if not hd:
        raise OSError(f"CreateDesktop 실패 err={ctypes.get_last_error()}")

    class SI(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("lpReserved", W.LPWSTR), ("lpDesktop", W.LPWSTR), ("lpTitle", W.LPWSTR),
                    ("dwX", W.DWORD), ("dwY", W.DWORD), ("dwXSize", W.DWORD), ("dwYSize", W.DWORD),
                    ("dwXCountChars", W.DWORD), ("dwYCountChars", W.DWORD), ("dwFillAttribute", W.DWORD),
                    ("dwFlags", W.DWORD), ("wShowWindow", W.WORD), ("cbReserved2", W.WORD),
                    ("lpReserved2", ctypes.c_void_p), ("hStdInput", W.HANDLE), ("hStdOutput", W.HANDLE),
                    ("hStdError", W.HANDLE)]

    class PI(ctypes.Structure):
        _fields_ = [("hProcess", W.HANDLE), ("hThread", W.HANDLE), ("dwProcessId", W.DWORD), ("dwThreadId", W.DWORD)]

    si, pi = SI(), PI()
    si.cb = ctypes.sizeof(SI)
    si.lpDesktop = f"WinSta0\\{DESKTOP}"
    cmd = ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
    # CREATE_NO_WINDOW | DETACHED_PROCESS: 이 스크립트가 끝나도 크롬은 산다
    if not k32.CreateProcessW(None, cmd, None, None, False, 0x08000000 | 0x00000008, None, None,
                              ctypes.byref(si), ctypes.byref(pi)):
        u32.CloseDesktop(hd)
        raise OSError(f"CreateProcess 실패 err={ctypes.get_last_error()}")
    k32.CloseHandle(pi.hProcess)
    k32.CloseHandle(pi.hThread)
    return hd


if __name__ == "__main__":
    port, profile = int(sys.argv[1]), sys.argv[2]
    if alive(port):
        sys.exit(f"{port} 이미 떠 있음: {alive(port)}")
    args = [CHROME, f"--remote-debugging-port={port}", f"--user-data-dir={profile}", *FLAGS,
            "--window-size=1400,1000", "about:blank"]
    if "--visible" in sys.argv:
        subprocess.Popen(args, creationflags=0x00000008)
    else:
        spawn_hidden(args)
    for _ in range(60):
        if alive(port):
            print(f"{port} 떴음: {alive(port)}")
            sys.exit(0)
        time.sleep(1)
    sys.exit(f"{port} 60초 안에 안 뜸")
