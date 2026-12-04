"""네이버 블로그 스마트에디터 ONE 자동 입력 (Playwright).

네이버는 블로그 글쓰기 API를 2020년에 종료했기 때문에 브라우저를 직접 조작합니다.
로그인은 `python -m blogauto login` 으로 한 번 직접 해두면 브라우저 프로필에 저장됩니다.
에디터 화면 구조는 네이버가 바꿀 수 있으므로, 선택자는 아래 SEL 에 모아두었습니다.
실패하면 logs/ 에 스크린샷이 남습니다.
"""
from __future__ import annotations

import base64
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import BrowserContext, Frame, Page, sync_playwright

from .config import LOG_DIR, PROFILE_DIR

SEL = {
    "title": ".se-documentTitle .se-text-paragraph, .se-title-text .se-text-paragraph",
    "body_first": ".se-component.se-text .se-text-paragraph",
    "components": ".se-content .se-component",
    "image_component": ".se-component.se-image",
    "image_button": "button.se-image-toolbar-button, button[data-name='image']",
    "popup_cancel": ".se-popup-button-cancel",          # '작성 중인 글이 있습니다' → 취소
    "help_close": ".se-help-panel-close-button",
    "publish_open": "button[class*='publish_btn']",
    "tag_input": "#tag-input, input[class*='tag_input']",
    "publish_confirm": "button[class*='confirm_btn']",
    "category_button": "button[class*='selectbox_button']",
    "save_draft": "button[class*='save_btn']",
}

MOD = "Meta" if sys.platform == "darwin" else "Control"


def open_context(p, headless: bool) -> BrowserContext:
    PROFILE_DIR.mkdir(exist_ok=True)
    ctx = p.chromium.launch_persistent_context(
        str(PROFILE_DIR),
        headless=headless,
        locale="ko-KR",
        viewport={"width": 1400, "height": 1000},
        args=["--disable-blink-features=AutomationControlled"],
        permissions=["clipboard-read", "clipboard-write"],
    )
    return ctx


def login_interactive() -> None:
    """브라우저를 띄워 사용자가 직접 로그인. 로그인 상태는 .browser_profile 에 저장."""
    with sync_playwright() as p:
        ctx = open_context(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://nid.naver.com/nidlogin.login")
        print("열린 브라우저에서 네이버에 로그인하세요. ('로그인 상태 유지' 체크 권장)")
        print("로그인을 마쳤으면 여기서 Enter 를 누르세요.")
        input()
        page.goto("https://www.naver.com")
        ok = page.locator("a[href*='nidlogin.logout'], .MyView-module__link_logout___").count() > 0
        print("로그인 확인됨." if ok else "로그인 여부를 확인하지 못했습니다. 브라우저에서 직접 확인해주세요.")
        ctx.close()


def _screenshot(page: Page, name: str) -> Path:
    LOG_DIR.mkdir(exist_ok=True)
    path = LOG_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{name}.png"
    try:
        page.screenshot(path=str(path), full_page=True)
    except Exception:  # noqa: BLE001
        pass
    return path


def _editor_frame(page: Page, timeout: float = 30) -> Frame:
    """에디터는 mainFrame iframe 안에 있을 때가 많다. 제목 영역이 있는 프레임을 찾는다."""
    end = time.time() + timeout
    while time.time() < end:
        for fr in page.frames:
            try:
                if fr.locator(SEL["title"]).count() > 0:
                    return fr
            except Exception:  # noqa: BLE001
                continue
        time.sleep(0.5)
    raise RuntimeError("에디터를 찾지 못했습니다. 로그인이 풀렸는지 확인하세요 (python -m blogauto login).")


def _dismiss_popups(fr: Frame) -> None:
    for key in ("popup_cancel", "help_close"):
        loc = fr.locator(SEL[key])
        try:
            if loc.count() > 0 and loc.first.is_visible():
                loc.first.click()
                time.sleep(0.5)
        except Exception:  # noqa: BLE001
            pass


def _clipboard_write_html(page: Page, html: str, text: str) -> None:
    page.evaluate(
        """async ([html, text]) => {
            const item = new ClipboardItem({
              'text/html': new Blob([html], {type: 'text/html'}),
              'text/plain': new Blob([text], {type: 'text/plain'}),
            });
            await navigator.clipboard.write([item]);
        }""",
        [html, text],
    )


def _clipboard_write_png(page: Page, png_path: Path) -> None:
    b64 = base64.b64encode(png_path.read_bytes()).decode()
    page.evaluate(
        """async (b64) => {
            const bin = atob(b64); const arr = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
            await navigator.clipboard.write([new ClipboardItem({'image/png': new Blob([arr], {type: 'image/png'})})]);
        }""",
        b64,
    )


def _body_text_len(fr: Frame) -> int:
    return fr.evaluate("() => (document.querySelector('.se-content') || document.body).innerText.length")


def _count(fr: Frame, sel: str) -> int:
    return fr.locator(sel).count()


def _caret_to_end(page: Page, fr: Frame) -> None:
    """문서 맨 끝 텍스트 줄로 커서를 옮긴다. 마지막이 이미지면 그 뒤에 빈 줄을 만든다."""
    comps = fr.locator(SEL["components"])
    last = comps.nth(comps.count() - 1)
    cls = last.get_attribute("class") or ""
    if "se-text" in cls:
        last.locator(".se-text-paragraph").last.click()
        page.keyboard.press("End")
        if fr.evaluate("() => { const s = window.getSelection(); return s && s.anchorNode ? "
                       "(s.anchorNode.textContent || '').trim().length : 0 }") > 0:
            page.keyboard.press("Enter")
    else:
        last.click()
        page.keyboard.press("Enter")
        time.sleep(0.4)


def _insert_html(page: Page, fr: Frame, seg: dict) -> None:
    before = _body_text_len(fr)
    try:
        _clipboard_write_html(page, seg["html"], seg["text"])
        page.keyboard.press(f"{MOD}+V")
        time.sleep(0.6)
    except Exception as e:  # noqa: BLE001
        print(f"  클립보드 붙여넣기 실패({type(e).__name__}), 직접 입력으로 전환")
    if _body_text_len(fr) <= before:
        # 붙여넣기가 안 먹으면 일반 텍스트로 입력
        for i, line in enumerate(seg["text"].split("\n")):
            if i:
                page.keyboard.press("Enter")
            page.keyboard.insert_text(line)
    page.keyboard.press("Enter")


def _insert_image(page: Page, fr: Frame, path: Path) -> None:
    before = _count(fr, SEL["image_component"])
    try:
        _clipboard_write_png(page, path)
        page.keyboard.press(f"{MOD}+V")
    except Exception as e:  # noqa: BLE001
        print(f"  이미지 붙여넣기 실패({type(e).__name__})")
    if not _wait_for(lambda: _count(fr, SEL["image_component"]) > before, 15):
        # 대안: 툴바 '사진' 버튼 → 파일 선택
        with page.expect_file_chooser(timeout=10000) as fc:
            fr.locator(SEL["image_button"]).first.click()
        fc.value.set_files(str(path))
        if not _wait_for(lambda: _count(fr, SEL["image_component"]) > before, 30):
            raise RuntimeError(f"이미지 업로드 실패: {path.name}")
    time.sleep(1.5)  # 업로드 마무리 대기
    _caret_to_end(page, fr)


def _wait_for(cond, timeout: float) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if cond():
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    return False


def _select_category(fr: Frame, name: str) -> None:
    try:
        fr.locator(SEL["category_button"]).first.click()
        time.sleep(0.5)
        fr.get_by_text(name, exact=True).first.click()
    except Exception:  # noqa: BLE001
        print(f"  카테고리 '{name}' 선택 실패 — 기본 카테고리로 발행됩니다.")


def post_to_naver(title: str, segments: list[dict], tags: list[str], cfg_naver: dict) -> str:
    """글을 작성하고 발행(또는 임시저장). 발행 시 글 주소를 반환."""
    blog_id = cfg_naver["blog_id"]
    mode = cfg_naver.get("mode", "draft")
    with sync_playwright() as p:
        ctx = open_context(p, headless=bool(cfg_naver.get("headless", False)))
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://blog.naver.com")
        try:
            page.goto(f"https://blog.naver.com/{blog_id}?Redirect=Write", wait_until="domcontentloaded")
            if "nidlogin" in page.url:
                raise RuntimeError("네이버 로그인이 풀렸습니다. `python -m blogauto login` 으로 다시 로그인하세요.")
            fr = _editor_frame(page)
            time.sleep(2)
            _dismiss_popups(fr)

            # 제목
            fr.locator(SEL["title"]).first.click()
            page.keyboard.insert_text(title)

            # 본문
            fr.locator(SEL["body_first"]).first.click()
            for i, seg in enumerate(segments, 1):
                print(f"  본문 입력 {i}/{len(segments)} ({seg['kind']})")
                if seg["kind"] == "image":
                    _insert_image(page, fr, seg["path"])
                else:
                    _insert_html(page, fr, seg)
            _screenshot(page, "filled")

            if mode != "publish":
                fr.locator(SEL["save_draft"]).first.click()
                time.sleep(3)
                _screenshot(page, "draft_saved")
                return "draft"

            # 발행 레이어: 카테고리, 태그, 발행
            fr.locator(SEL["publish_open"]).first.click()
            time.sleep(1.5)
            if cfg_naver.get("category"):
                _select_category(fr, cfg_naver["category"])
            tag_input = fr.locator(SEL["tag_input"]).first
            tag_input.click()
            for t in tags:
                page.keyboard.insert_text(t)
                page.keyboard.press("Enter")
                time.sleep(0.2)
            _screenshot(page, "publish_layer")
            fr.locator(SEL["publish_confirm"]).last.click()

            ok = _wait_for(lambda: re.search(r"(PostView|/\d{9,})", page.url) is not None, 30)
            _screenshot(page, "published")
            if not ok:
                raise RuntimeError("발행 후 글 주소를 확인하지 못했습니다. 블로그에서 직접 확인해주세요.")
            m = re.search(r"logNo=(\d+)", page.url) or re.search(r"/(\d{9,})", page.url)
            return f"https://blog.naver.com/{blog_id}/{m.group(1)}" if m else page.url
        except Exception:
            shot = _screenshot(page, "error")
            print(f"  오류 화면 저장: {shot}")
            raise
        finally:
            ctx.close()
