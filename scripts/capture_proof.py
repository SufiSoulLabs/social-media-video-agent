#!/usr/bin/env python3
"""Exhibit B Real Web & Document Evidence Proof Capture (v15.0).

Captures real, authentic high-DPI screenshots of public filings, pricing tables,
article excerpts, or local HTML proof plates via headless Chromium + optional
archival cotton-paper tint and hand-drawn crimson forensic highlight box.

Security:
- Strictly accepts public https:// URLs (blocks loopback, RFC1918, link-local,
  metadata 169.254.169.254, IPv6 private ranges, and http:// / private redirects
  via Playwright route interception) OR existing local .html/.htm files.

Usage (both positional and flag styles supported):
  python3 scripts/capture_proof.py ./filing.html ./proof.png --highlight ".clause"
  python3 scripts/capture_proof.py https://example.com ./proof.png --highlight "h1"
  python3 scripts/capture_proof.py --html ./filing.html --out ./proof.png --highlight-selector ".clause"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_common import find_chromium_executable, validate_public_https_url


def _apply_archival_paper_grade(im: Image.Image) -> Image.Image:
    """Subtle warm cotton-paper tone + crisp archival border so screenshots match Exhibit B paper."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    tint = np.array([247.0 / 255.0, 243.0 / 255.0, 234.0 / 255.0], dtype=np.float32)
    graded = np.clip(arr * tint[None, None, :], 0, 255).astype(np.uint8)
    out = Image.fromarray(graded, mode="RGB")
    draw = ImageDraw.Draw(out)
    w, h = out.size
    draw.rectangle([0, 0, w - 1, h - 1], outline=(22, 31, 48), width=3)
    return out


def capture_proof(
    out_path: Path,
    url: str | None = None,
    html_file: Path | None = None,
    html_text: str | None = None,
    selector: str | None = None,
    highlight_selector: str | None = None,
    width: int = 1200,
    height: int = 860,
    archival_grade: bool = True,
    timeout_ms: int = 15_000,
) -> Path:
    """Capture a crisp proof screenshot from a vetted public https:// URL, local .html file, or inline HTML."""
    from playwright.sync_api import sync_playwright

    target_uri: str | None = None
    is_remote = False
    if url:
        safe_url, _ = validate_public_https_url(url)
        target_uri = safe_url
        is_remote = True
    elif html_file is not None:
        hp = Path(html_file).resolve()
        if not hp.exists() or hp.suffix.lower() not in (".html", ".htm"):
            raise ValueError(f"Expected an existing .html/.htm file (got {html_file})")
        target_uri = hp.as_uri()
    elif html_text is None:
        raise ValueError("Provide a URL, --html file, or html_text")

    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_raw = out_path.with_suffix(".raw.png")

    try:
        with sync_playwright() as p:
            launch_kw: dict = {
                "headless": True,
                "args": ["--disable-dev-shm-usage", "--font-render-hinting=none", "--force-color-profile=srgb"],
            }
            exe = find_chromium_executable(p)
            if exe and exe != p.chromium.executable_path:
                launch_kw["executable_path"] = exe
            browser = p.chromium.launch(**launch_kw)
            ctx = None
            try:
                ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
                page = ctx.new_page()

                if is_remote:
                    def _guard_route(route):
                        req_url = route.request.url
                        parsed = urlparse(req_url)
                        if parsed.scheme in ("data", "blob"):
                            route.continue_()
                            return
                        try:
                            validate_public_https_url(req_url)
                            route.continue_()
                        except ValueError:
                            route.abort("blockedbyclient")

                    page.route("**/*", _guard_route)

                if html_text is not None:
                    page.set_content(html_text, wait_until="load")
                else:
                    resp = page.goto(target_uri, wait_until="networkidle" if is_remote else "load", timeout=timeout_ms)
                    if is_remote:
                        # Re-verify final post-redirect URL
                        validate_public_https_url(page.url)
                        if resp is not None and resp.status >= 400:
                            raise RuntimeError(f"Proof capture HTTP error {resp.status} for {page.url}")

                if highlight_selector:
                    page.evaluate(
                        """(sel) => {
                            const el = document.querySelector(sel);
                            if (!el) return;
                            el.style.outline = '4px solid #C62828';
                            el.style.outlineOffset = '6px';
                            el.style.backgroundColor = 'rgba(242, 197, 107, 0.34)';
                        }""",
                        highlight_selector,
                    )

                if selector:
                    loc = page.locator(selector).first
                    loc.screenshot(path=str(tmp_raw), timeout=timeout_ms)
                else:
                    page.screenshot(path=str(tmp_raw), full_page=False, timeout=timeout_ms)
            finally:
                if ctx is not None:
                    try:
                        ctx.close()
                    except Exception:
                        pass
                browser.close()

        im = Image.open(tmp_raw).convert("RGB")
        if archival_grade:
            im = _apply_archival_paper_grade(im)
        im.save(out_path, format="PNG")
        return out_path
    finally:
        try:
            if tmp_raw.exists():
                tmp_raw.unlink()
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Capture real high-DPI documentary evidence plates (v15.0).")
    ap.add_argument("target", nargs="?", help="Optional positional public https:// URL or local .html/.htm path")
    ap.add_argument("out_pos", nargs="?", type=Path, help="Optional positional output PNG path")
    ap.add_argument("--url", help="Public https:// URL to capture")
    ap.add_argument("--html", type=Path, help="Local .html filing/receipt excerpt to capture")
    ap.add_argument("--out", type=Path, help="Output PNG path")
    ap.add_argument("--selector", help="Optional CSS selector to crop tightly")
    ap.add_argument("--highlight-selector", "--highlight", dest="highlight_selector",
                    help="Optional CSS selector to frame in crimson forensic box")
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--height", type=int, default=860)
    ap.add_argument("--no-grade", action="store_true", help="Disable warm cotton-paper archival tone")
    args = ap.parse_args(argv)

    url = args.url
    html_file = args.html
    if args.target and not url and not html_file:
        if str(args.target).startswith(("http://", "https://")):
            url = args.target
        else:
            html_file = Path(args.target)
    out_path = args.out or args.out_pos
    if out_path is None:
        ap.error("Provide output path via positional <out.png> or --out <out.png>")

    out = capture_proof(
        out_path=out_path,
        url=url,
        html_file=html_file,
        selector=args.selector,
        highlight_selector=args.highlight_selector,
        width=args.width,
        height=args.height,
        archival_grade=not args.no_grade,
    )
    print(f"[OK] Captured proof plate: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
