#!/usr/bin/env python3
"""Sanitized excerpt of the YouTube-Studio upload runner (Chrome-CDP, private-first).

This is a CONDENSED ILLUSTRATION of the mechanics, not the live tooling.
- Standard library only (no websocket-client / requests / browser-automation package).
- Talks to an ALREADY-RUNNING, ALREADY-LOGGED-IN Chrome/Edge over CDP on localhost.
- Holds NO credentials, cookies or tokens by design.
- Operator paths / channel id are placeholders here.
"""

from __future__ import annotations

import base64
import json
import os
import socket
import struct
import urllib.parse
import urllib.request

CDP_PORT = int(os.environ.get("YT_CDP_PORT", "9222"))


# --------------------------------------------------------------- minimal CDP client
# A tiny RFC-6455 WebSocket client + JSON-RPC on the Chrome DevTools Protocol.
class CDP:
    def __init__(self, url: str, timeout: float = 60.0):
        u = urllib.parse.urlparse(url)
        host, port = u.hostname, u.port or 80
        self.sock = socket.create_connection((host, port), timeout=15)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET {u.path} HTTP/1.1\r\nHost: {host}:{port}\r\n"
            "Upgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        head, self._buf = buf.split(b"\r\n\r\n", 1)
        assert b" 101 " in head.split(b"\r\n")[0] + b" "
        self._id = 0

    # ... frame read/write omitted (masking, continuation frames) ...

    def call(self, method: str, **params):
        """Send one CDP command and return its result (id-correlated)."""
        self._id += 1
        msg = json.dumps({"id": self._id, "method": method, "params": params})
        self._send_frame(0x1, msg.encode())
        while True:
            data = json.loads(self._read_frame())
            if data.get("id") == self._id:
                return data.get("result", {})

    def eval(self, expr: str):
        """Evaluate JS in the page and return the value.
        (This is a class method mapping to CDP Runtime.evaluate -- NOT the Python
        builtin eval(); nothing from the host interpreter is executed.)"""
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True,
                      awaitPromise=True)
        return r.get("result", {}).get("value")


def first_page_ws(port: int) -> str:
    """Discover the page's websocket debugger URL from the HTTP endpoint."""
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json") as r:
        targets = json.load(r)
    page = next(t for t in targets if t.get("type") == "page")
    return page["webSocketDebuggerUrl"]


# --------------------------------------------------------------- the upload sequence
# Studio is a SPA: deep-links fall back to the list, radios live in a CLOSED
# shadow-DOM, title/description are light-DOM contenteditable. So we click the
# menu and walk shadowRoot recursively.

SHADOW_WALK = r"""
const walk = (root, cb) => {
  for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot, cb);
    cb(el);
  }
};
"""


def run_upload(cdp: CDP, mp4_path: str, title: str, description: str) -> str:
    # 1) open the Shorts studio page; recover from a stale beforeunload dialog if it blocks
    cdp.call("Page.navigate", url="https://studio.youtube.com/<channel>/videos/short")

    # 2) Create -> Upload video (button is inside a closed shadow root)
    cdp.eval(SHADOW_WALK + r"""
      let btn; walk(document, el => {
        if (el.tagName === 'BUTTON' && el.getAttribute('aria-label') === 'Create') btn = el;
      }); btn && btn.click();
    """)

    # 3) set the file into the hidden <input name=Filedata> -- no click needed
    cdp.call("DOM.setFileInputFiles",
             files=[mp4_path], nodeId=_query_node(cdp, "input[name=Filedata]"))

    # 4) title + description (light-DOM contenteditable #textbox)
    cdp.eval(f"""
      const set = (sel, text) => {{
        const ed = document.querySelector(sel + ' #textbox');
        if (!ed) return;
        ed.focus(); document.execCommand('selectAll');
        document.execCommand('insertText', false, text);
        ed.dispatchEvent(new Event('input', {{ bubbles: true }}));
      }};
      set('#title-textarea', {json.dumps(title)});
      set('#description-textarea', {json.dumps(description)});
    """)

    # 5) audience = not made for kids
    cdp.eval(SHADOW_WALK + """
      let r; walk(document, el => {
        if (el.getAttribute && el.getAttribute('name') === 'VIDEO_MADE_FOR_KIDS_NOT_MFK') r = el;
      }); r && r.click();
    """)

    # 6) CRITICAL: visibility = PRIVATE. Without this selection Studio saves only a DRAFT.
    cdp.eval("document.querySelector('button#step-badge-3').click()")
    cdp.eval(SHADOW_WALK + """
      let r; walk(document, el => {
        if (el.getAttribute && el.getAttribute('name') === 'PRIVATE') r = el;
      }); r && r.click();
    """)

    # 7) Save (never "Publish"); wait for "all changes saved"
    _click_button(cdp, "Save")
    _wait_text(cdp, "All changes saved")

    # 8) AI-disclosure = yes on the edit page
    video_id = _current_video_id(cdp)
    cdp.call("Page.navigate", url=f"https://studio.youtube.com/video/{video_id}/edit")
    cdp.eval(SHADOW_WALK + """
      let r; walk(document, el => {
        if (el.getAttribute && el.getAttribute('name') === 'VIDEO_HAS_ALTERED_CONTENT_YES') r = el;
      }); r && r.click();
    """)
    _click_button(cdp, "Save")

    # 9) VERIFY (not optional): read the list row back; exit 0 only if private + AI = yes.
    assert _verify_private(cdp, video_id), "visibility is not PRIVATE"
    assert _verify_ai_label(cdp, video_id), "AI label not confirmed"
    return video_id


# helpers _query_node / _click_button / _wait_text / _current_video_id / _verify_* omitted.
if __name__ == "__main__":
    ws = first_page_ws(CDP_PORT)
    cdp = CDP(ws)
    vid = run_upload(cdp, "<mp4>", "<title>", "<description>")
    print(f"[upload] ok, video id {vid}")
