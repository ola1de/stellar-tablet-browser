#!/usr/bin/env python3
"""TabDesk Browser patcher — runs AFTER scripts/apply_kiwi_160_patches.py.

Idempotent. Security patches fail loudly (nonzero exit) if their exact
patterns are not found; cosmetic patches warn and continue.

BRANDING LIVES HERE: to rename the product later, edit BRAND below and the
android_default_version_name / chrome_public_manifest_package lines in
.build/tabdesk/args.gn. Nothing else should need to change.

Deferred items (documented, not silently dropped):

* Desktop user-agent default on tablets: Chromium 160 Android already
  serves a desktop UA on tablet form factors (the kDesktopSite content
  setting defaults to desktop on tablets via DeviceFormFactor). No code
  patch is applied here because a blind pref patch against an unverified
  160 file layout risks a late compile failure; the Phase 1a emulator
  verdict will confirm the behaviour on a 2560x1600 tablet profile, and
  a targeted patch will follow only if that verdict shows a mobile UA.

* "Tablet Extension Market" app-menu item: a correct menu item needs a
  new R.id (ids.xml), a new IDS string (chrome_strings.grd), a ListItem
  builder in AppMenuPropertiesDelegateImpl, and a click handler in
  ChromeTabbedActivity — four pattern-dependent edits against Chromium
  160 sources we cannot compile-check locally. For v0.1 we instead set
  the default homepage to the Market page (guarded patch below) and
  keep the Kiwi Next Manage Extensions / Chrome Web Store menu items.
  The menu item is planned for v0.2 once a green v0.1 build proves the
  pipeline.

* New Tab Page redesign: out of scope for v0.1 by design.
"""

from __future__ import annotations

import argparse
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path

BRAND = {
    "app_name": "TabDesk",
    "market_url": "https://ola1de.github.io/tabdesk-browser/",
    # Icon palette (RGBA): deep navy background, blue tab glyphs.
    "icon_bg": (15, 42, 92, 255),
    "icon_tab_back": (96, 165, 250, 255),
    "icon_tab_mid": (59, 130, 246, 255),
    "icon_tab_front": (37, 99, 235, 255),
    "icon_bar": (255, 255, 255, 255),
}

RESULTS: list[str] = []
FAILURES: list[str] = []


def log(item: str) -> None:
    RESULTS.append(item)
    print(item, flush=True)


def fail(item: str) -> None:
    FAILURES.append(item)
    print(f"FAILED:{item}", flush=True)


def _read(path: Path) -> str | None:
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def replace_exact(path: Path, old: str, new: str, label: str, *, required: bool) -> None:
    """Replace an exact substring once. `required` failures abort the build."""
    content = _read(path)
    if content is None:
        (fail if required else log)(f"missing-file:{label}:{path}")
        return
    if new in content and old not in content:
        log(f"already:{label}")
        return
    if old not in content:
        (fail if required else log)(f"pattern-not-found:{label}:{path}")
        return
    _write(path, content.replace(old, new, 1))
    log(f"applied:{label}")


def replace_regex(path: Path, pattern: str, replacement: str, label: str, *, required: bool) -> None:
    content = _read(path)
    if content is None:
        (fail if required else log)(f"missing-file:{label}:{path}")
        return
    updated, count = re.subn(pattern, replacement, content, count=1, flags=re.MULTILINE)
    if count != 1:
        (fail if required else log)(f"pattern-not-found:{label}:{path}")
        return
    _write(path, updated)
    log(f"applied:{label}")


# --------------------------------------------------------------------------
# Branding: names
# --------------------------------------------------------------------------

def patch_branding_names(src: Path) -> None:
    app_name = BRAND["app_name"]
    for res_dir in ("res_chromium_base", "res_chromium"):
        channel = src / "chrome/android/java" / res_dir / "values/channel_constants.xml"
        content = _read(channel)
        if content is None:
            continue
        if f">{app_name}</string>" in content:
            log(f"already:channel_constants_app_name:{res_dir}")
            continue
        replace_regex(
            channel,
            r'<string name="app_name"[^>]*>[^<]+</string>',
            f'<string name="app_name" translatable="false">{app_name}</string>',
            f"channel_constants_app_name:{res_dir}",
            required=(res_dir == "res_chromium_base"),
        )

    strings_grd = src / "chrome/app/chromium_strings.grd"
    content = _read(strings_grd)
    if content is None:
        fail("missing-file:product_name_strings:chrome/app/chromium_strings.grd")
        return
    updated = content.replace("Kiwi Next", app_name)
    # If the Kiwi branding step did not run, rename the product messages.
    updated = re.sub(
        r'(<message name="IDS_(?:SHORT_)?PRODUCT_NAME"[^>]*>\s*)Chromium(\s*</message>)',
        rf"\1{app_name}\2",
        updated,
    )
    if updated != content:
        _write(strings_grd, updated)
        log("applied:product_name_strings")
    else:
        log("already:product_name_strings")


# --------------------------------------------------------------------------
# Branding: icons (pure-Python PNG writer, no PIL dependency)
# --------------------------------------------------------------------------

def _png_bytes(width: int, height: int, pixel_fn) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter: none
        for x in range(width):
            raw.extend(pixel_fn(x, y, width, height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)  # RGBA
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def _rounded_rect(x: int, y: int, w: int, h: int, x0: float, y0: float, x1: float, y1: float, r: float) -> bool:
    """True if pixel (x,y) of a wxh canvas is inside the rounded rect (fractions)."""
    px, py = x / w, y / h
    if px < x0 or px > x1 or py < y0 or py > y1:
        return False
    cx = min(max(px, x0 + r), x1 - r)
    cy = min(max(py, y0 + r), y1 - r)
    return (px - cx) ** 2 + (py - cy) ** 2 <= r * r


def _foreground_pixel(x: int, y: int, w: int, h: int):
    # Three overlapping browser tabs; test front-to-back so the front tab wins.
    if _rounded_rect(x, y, w, h, 0.32, 0.18, 0.86, 0.68, 0.07):
        # White address bar inside the front tab.
        if _rounded_rect(x, y, w, h, 0.40, 0.28, 0.78, 0.38, 0.05):
            return BRAND["icon_bar"]
        return BRAND["icon_tab_front"]
    if _rounded_rect(x, y, w, h, 0.24, 0.24, 0.78, 0.74, 0.07):
        return BRAND["icon_tab_mid"]
    if _rounded_rect(x, y, w, h, 0.16, 0.30, 0.70, 0.80, 0.07):
        return BRAND["icon_tab_back"]
    return (0, 0, 0, 0)


def _background_pixel(x: int, y: int, w: int, h: int):
    return BRAND["icon_bg"]


def _png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:24]
    except OSError:
        return None
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def patch_icons(src: Path) -> None:
    replaced = 0
    for res_dir in ("res_chromium_base", "res_chromium"):
        base = src / "chrome/android/java" / res_dir
        if not base.exists():
            continue
        for mipmap in sorted(base.glob("mipmap-*")):
            for name, pixel_fn in (
                ("layered_app_icon.png", _foreground_pixel),
                ("app_icon.png", _foreground_pixel),
                ("ic_foreground.png", _foreground_pixel),
                ("layered_app_icon_background.png", _background_pixel),
                ("ic_background.png", _background_pixel),
            ):
                target = mipmap / name
                if not target.exists():
                    continue
                size = _png_size(target) or (192, 192)
                target.write_bytes(_png_bytes(size[0], size[1], pixel_fn))
                replaced += 1
    if replaced:
        log(f"applied:tabdesk_icons:{replaced}_files")
    else:
        log("deferred:tabdesk_icons:no_icon_files_found")


# --------------------------------------------------------------------------
# Security: disable Kiwi Next loopback CDP TCP server (127.0.0.1:9222)
# --------------------------------------------------------------------------

TCP_BLOCK = (
    "  std::unique_ptr<net::ServerSocket> CreateForHttpServer() override {\n"
    "    // Kiwi Next: bind TCP 127.0.0.1:9222 for local MCP and chrome://inspect/#remote-debugging\n"
    "    std::unique_ptr<net::ServerSocket> tcp_socket(\n"
    "        new net::TCPServerSocket(nullptr, net::NetLogSource()));\n"
    '    if (tcp_socket->ListenWithAddressAndPort("127.0.0.1", 9222, kBackLog) ==\n'
    "        net::OK) {\n"
    "      return tcp_socket;\n"
    "    }\n"
    '    if (tcp_socket->ListenWithAddressAndPort("127.0.0.1", 0, kBackLog) ==\n'
    "        net::OK) {\n"
    "      return tcp_socket;\n"
    "    }\n"
    "    std::unique_ptr<net::UnixDomainServerSocket> socket(\n"
    "        new net::UnixDomainServerSocket(auth_callback_,\n"
    "                                        true /* use_abstract_namespace */));"
)

UNIX_ONLY_BLOCK = (
    "  std::unique_ptr<net::ServerSocket> CreateForHttpServer() override {\n"
    "    // TabDesk: loopback TCP CDP server disabled; abstract Unix socket only.\n"
    "    std::unique_ptr<net::UnixDomainServerSocket> socket(\n"
    "        new net::UnixDomainServerSocket(auth_callback_,\n"
    "                                        true /* use_abstract_namespace */));"
)

TCP_INCLUDES = (
    '#include "net/log/net_log_source.h"\n'
    '#include "net/socket/tcp_server_socket.h"\n'
    '#include "net/socket/unix_domain_server_socket_posix.h"'
)
UNIX_INCLUDES = '#include "net/socket/unix_domain_server_socket_posix.h"'

ALLOW_ORIGINS_BLOCK = (
    "void DevToolsServer::Start(bool allow_debug_permission) {\n"
    "  if (is_started_)\n"
    "    return;\n"
    "  // Kiwi Next: allow local WebSocket origins on 127.0.0.1:9222\n"
    "  base::CommandLine* command_line = base::CommandLine::ForCurrentProcess();\n"
    "  if (!command_line->HasSwitch(switches::kRemoteAllowOrigins)) {\n"
    '    command_line->AppendSwitchASCII(switches::kRemoteAllowOrigins, "*");\n'
    "  }"
)
ALLOW_ORIGINS_REVERTED = (
    "void DevToolsServer::Start(bool allow_debug_permission) {\n"
    "  if (is_started_)\n"
    "    return;"
)

INSPECT_KIWI_BLOCK = (
    "void InspectUI::UpdateRemoteDebuggingEnabled() {\n"
    "  // Kiwi Next: report active Android DevTools TCP server address\n"
    "  std::string address =\n"
    "      content::DevToolsAgentHost::GetRemoteDebuggingServerAddress();\n"
    "  if (address.empty()) {\n"
    '    address = "127.0.0.1:9222";\n'
    "  }\n"
    "  PrefService* local_state = g_browser_process->local_state();\n"
    "  const PrefService::Preference* pref =\n"
    "      local_state->FindPreference(prefs::kDevToolsRemoteDebuggingEnabled);\n"
    "  bool allowed = true;\n"
    "  bool enabled = (pref && pref->GetValue()->GetBool()) || !address.empty();\n"
    '  web_ui()->CallJavascriptFunctionUnsafe("updateRemoteDebuggingEnabled",\n'
    "                                         enabled, allowed, false, address);\n"
    "}"
)

INSPECT_ORIGINAL_BLOCK = (
    "void InspectUI::UpdateRemoteDebuggingEnabled() {\n"
    "  // TabDesk: report the real remote-debugging state; no TCP CDP server.\n"
    "  if (!base::FeatureList::IsEnabled(\n"
    "          features::kDevToolsAcceptDebuggingConnections)) {\n"
    '    web_ui()->CallJavascriptFunctionUnsafe("updateRemoteDebuggingEnabled",\n'
    "                                           /*enabled=*/false, /*allowed=*/false,\n"
    '                                           /*hidden=*/true, /*address=*/"");\n'
    "    return;\n"
    "  }\n"
    "  PrefService* local_state = g_browser_process->local_state();\n"
    "  const PrefService::Preference* pref =\n"
    "      local_state->FindPreference(prefs::kDevToolsRemoteDebuggingEnabled);\n"
    "  bool allowed =\n"
    "      local_state->GetBoolean(prefs::kDevToolsRemoteDebuggingAllowed);\n"
    "  bool enabled = allowed && pref->GetValue()->GetBool();\n"
    "  std::string address;\n"
    "  if (enabled) {\n"
    "    address = content::DevToolsAgentHost::GetRemoteDebuggingServerAddress();\n"
    "  }\n"
    '  web_ui()->CallJavascriptFunctionUnsafe("updateRemoteDebuggingEnabled",\n'
    "                                         enabled, allowed, false, address);\n"
    "}"
)


def patch_disable_tcp_cdp(src: Path) -> None:
    server_cc = src / "chrome/browser/android/devtools_server.cc"
    replace_exact(server_cc, TCP_BLOCK, UNIX_ONLY_BLOCK, "devtools_server_tcp_9222_removed", required=True)
    replace_exact(server_cc, TCP_INCLUDES, UNIX_INCLUDES, "devtools_server_tcp_includes_removed", required=False)
    replace_exact(
        server_cc, ALLOW_ORIGINS_BLOCK, ALLOW_ORIGINS_REVERTED,
        "devtools_server_allow_origins_removed", required=True,
    )
    inspect_cc = src / "chrome/browser/ui/webui/inspect/inspect_ui.cc"
    replace_exact(
        inspect_cc, INSPECT_KIWI_BLOCK, INSPECT_ORIGINAL_BLOCK,
        "inspect_ui_remote_debugging_reverted", required=True,
    )

    # Hard verification: no TCP listener remnants in the patched files.
    for path, label in ((server_cc, "devtools_server.cc"), (inspect_cc, "inspect_ui.cc")):
        content = _read(path) or ""
        if "9222" in content or "ListenWithAddressAndPort" in content:
            fail(f"security-verify:{label}:tcp_cdp_remnants_found")
        else:
            log(f"verified:no_tcp_cdp_in_{label}")


def patch_remove_mcp_bridge(src: Path) -> None:
    bridge = src / "extensions/kiwi_mcp_bridge"
    if bridge.exists():
        shutil.rmtree(bridge)
        log("applied:kiwi_mcp_bridge_removed_from_src")
    else:
        log("already:kiwi_mcp_bridge_absent")


# --------------------------------------------------------------------------
# Market: default homepage (guarded; menu item deferred to v0.2, see header)
# --------------------------------------------------------------------------

def patch_homepage_default(src: Path) -> None:
    market_url = BRAND["market_url"]
    candidates = (
        "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageManager.java",
        "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageState.java",
    )
    for rel in candidates:
        path = src / rel
        content = _read(path)
        if content is None:
            continue
        if market_url in content:
            log(f"already:homepage_default_market:{path.name}")
            return
        updated, count = re.subn(r'"https://www\.google\.com[^"]*"', f'"{market_url}"', content, count=1)
        if count == 1:
            _write(path, updated)
            log(f"applied:homepage_default_market:{path.name}")
            return
    log("deferred:homepage_default_market:no_google_homepage_literal_found")


# --------------------------------------------------------------------------
# Final verification
# --------------------------------------------------------------------------

def verify(src: Path) -> None:
    channel = src / "chrome/android/java/res_chromium_base/values/channel_constants.xml"
    content = _read(channel) or ""
    if f">{BRAND['app_name']}</string>" in content:
        log("verified:app_name_is_tabdesk")
    else:
        fail("verify:app_name_is_tabdesk")
    if (src / "extensions/kiwi_mcp_bridge").exists():
        fail("verify:kiwi_mcp_bridge_absent")
    else:
        log("verified:kiwi_mcp_bridge_absent")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply TabDesk patches on top of Kiwi Next patches")
    parser.add_argument("--chromium-src", required=True, type=Path, help="Path to Chromium src/")
    parser.add_argument(
        "--overlay-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to tabdesk-browser overlay root (unused; kept for symmetry)",
    )
    args = parser.parse_args(argv)
    src = args.chromium_src
    if not src.is_dir():
        print(f"ERROR: chromium src not found: {src}", file=sys.stderr)
        return 2

    patch_branding_names(src)
    patch_icons(src)
    patch_disable_tcp_cdp(src)
    patch_remove_mcp_bridge(src)
    patch_homepage_default(src)
    verify(src)

    print(f"TabDesk patcher: {len(RESULTS)} ok/deferred, {len(FAILURES)} failures")
    if FAILURES:
        print("TabDesk patcher FAILED:", file=sys.stderr)
        for item in FAILURES:
            print(f"  {item}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
