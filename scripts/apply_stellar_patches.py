#!/usr/bin/env python3
"""Stellar patcher — runs AFTER scripts/apply_kiwi_160_patches.py.

Stellar Tablet Desktop Browser (app label "Stellar"). Idempotent.
Security patches fail loudly (nonzero exit) if their exact patterns are
not found; cosmetic patches warn and continue.

BRANDING LIVES HERE: to rename the product later, edit BRAND below and
the android_default_version_name / chrome_public_manifest_package lines
in .build/stellar/args.gn (+ args-x64.gn). Nothing else should need to
change. Icon assets live in .build/stellar/icons/ (icon-<n>.png full
icon, fg-<n>.png adaptive foreground glyph).

Name note: never use the exact label "Stellar Browser" alone in
store-facing text (an unrelated legacy app uses it); app label is
"Stellar", full name "Stellar Tablet Desktop Browser".

Deferred items (documented, not silently dropped):

* Desktop user-agent default on tablets: Chromium 160 Android already
  serves a desktop UA on tablet form factors (the kDesktopSite content
  setting defaults to desktop on tablets via DeviceFormFactor). No code
  patch is applied here because a blind pref patch against an unverified
  160 file layout risks a late compile failure; the emulator verdict
  will confirm the behaviour on a 2560x1600 tablet profile, and a
  targeted patch will follow only if that verdict shows a mobile UA.

* "Tablet Extension Market" app-menu item: a correct menu item needs a
  new R.id (ids.xml), a new IDS string (chrome_strings.grd), a ListItem
  builder in AppMenuPropertiesDelegateImpl, and a click handler in
  ChromeTabbedActivity — four pattern-dependent edits against Chromium
  160 sources we cannot compile-check locally. For v0.1 we instead set
  the default homepage to the Market page (patch below) and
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
    "app_name": "Stellar",
    "market_url": "https://ola1de.github.io/stellar-tablet-browser/",
    # Icon background: midnight plum #2b1035 (matches .build/stellar/icons).
    "icon_bg": (43, 16, 53, 255),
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
# Branding: icons (assets in .build/stellar/icons/, sized per mipmap)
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


def patch_icons(src: Path, overlay_root: Path) -> None:
    icons_dir = overlay_root / ".build/stellar/icons"
    if not icons_dir.is_dir():
        fail(f"missing-icons-dir:{icons_dir}")
        return
    replaced = 0
    for res_dir in ("res_chromium_base", "res_chromium"):
        base = src / "chrome/android/java" / res_dir
        if not base.exists():
            continue
        for mipmap in sorted(base.glob("mipmap-*")):
            for name, kind in (
                ("layered_app_icon.png", "fg"),
                ("ic_foreground.png", "fg"),
                ("app_icon.png", "icon"),
                ("layered_app_icon_background.png", "bg"),
                ("ic_background.png", "bg"),
            ):
                target = mipmap / name
                if not target.exists():
                    continue
                size = _png_size(target) or (192, 192)
                if kind == "bg":
                    target.write_bytes(_png_bytes(size[0], size[1], _background_pixel))
                    replaced += 1
                    continue
                asset = icons_dir / f"{kind}-{size[0]}.png"
                if not asset.exists():
                    log(f"deferred:stellar_icon_no_asset:{kind}-{size[0]}:{target}")
                    continue
                target.write_bytes(asset.read_bytes())
                replaced += 1
    if replaced:
        log(f"applied:stellar_icons:{replaced}_files")
    else:
        log("deferred:stellar_icons:no_icon_files_found")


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
    "    // Stellar: loopback TCP CDP server disabled; abstract Unix socket only.\n"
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
    "  // Stellar: report the real remote-debugging state; no TCP CDP server.\n"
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
    """Default homepage = Tablet Extension Market.

    Chromium 160 Android: HOMEPAGE_USE_DEFAULT_URI defaults true, and
    getDefaultHomepageGurlInternal() falls back to the NTP when no
    partner homepage provider exists. Replace that final fallback with
    the Market URL so the home button (and zero-tab state) opens the
    Market by default; users can still change it in Settings.

    The real Chromium 160 fallback is wrapped in LINT markers
    (confirmed from run 50726270638's pattern-not-found failure and the
    upstream HomepageManager.java, 21 Dec 2026):

        // LINT.IfChange(HomepageDefaultToNtp)
        return getNtpUrl(isIncognito);
        // LINT.ThenChange(...:HomepageDefaultToNtp)

    Match that block indent-agnostically and preserve its indentation.
    If neither the LINT block nor the older bare shape matches, log a
    diagnostic excerpt and defer (homepage stays NTP) instead of
    failing the whole build over a non-core default; the excerpt makes
    the next fix evidence-based rather than another guess.
    """
    market_url = BRAND["market_url"]
    path = src / "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageManager.java"
    content = _read(path)
    if content is None:
        fail(f"missing-file:homepage_default_market:{path}")
        return
    if market_url in content:
        log("already:homepage_default_market")
        return
    lint_block = re.compile(
        r"(?P<indent>[ \t]*)// LINT\.IfChange\(HomepageDefaultToNtp\)\n"
        r"[ \t]*return getNtpUrl\(isIncognito\);\n"
        r"[ \t]*// LINT\.ThenChange\([^)]*HomepageDefaultToNtp\)\n"
    )
    match = lint_block.search(content)
    if match is not None:
        indent = match.group("indent")
        replacement = (
            f"{indent}// Stellar: default homepage is the Tablet Extension Market.\n"
            f'{indent}return new GURL("{market_url}");\n'
        )
        _write(path, lint_block.sub(replacement, content, count=1))
        log("applied:homepage_default_market")
        return
    bare_block = re.compile(
        r"(?P<indent>[ \t]*)return getNtpUrl\(isIncognito\);\n"
        r"(?P<tail>[ \t]*\}\n"
        r"\n"
        r"[ \t]*/\*\*\n"
        r"[ \t]*\* Determines whether the homepage is set to something other than the NTP or empty/null\.)"
    )
    match = bare_block.search(content)
    if match is not None:
        indent = match.group("indent")
        replacement = (
            f"{indent}// Stellar: default homepage is the Tablet Extension Market.\n"
            f'{indent}return new GURL("{market_url}");\n'
            f"{match.group('tail')}"
        )
        _write(path, bare_block.sub(replacement, content, count=1))
        log("applied:homepage_default_market")
        return
    anchor = content.find("HomepageDefaultToNtp")
    if anchor == -1:
        anchor = content.find("getDefaultHomepageGurlInternal")
    if anchor != -1:
        excerpt = content[max(0, anchor - 200) : anchor + 800]
        print(f"diagnostic:homepage_default_market excerpt:\n{excerpt}", flush=True)
    log("deferred:homepage_default_market:pattern-not-found")


# --------------------------------------------------------------------------
# Final verification
# --------------------------------------------------------------------------

def verify(src: Path) -> None:
    channel = src / "chrome/android/java/res_chromium_base/values/channel_constants.xml"
    content = _read(channel) or ""
    if f">{BRAND['app_name']}</string>" in content:
        log("verified:app_name_is_stellar")
    else:
        fail("verify:app_name_is_stellar")
    if (src / "extensions/kiwi_mcp_bridge").exists():
        fail("verify:kiwi_mcp_bridge_absent")
    else:
        log("verified:kiwi_mcp_bridge_absent")
    homepage = _read(src / "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageManager.java") or ""
    if BRAND["market_url"] in homepage:
        log("verified:homepage_default_is_market")
    else:
        # Non-core default: patch_homepage_default already logged a
        # diagnostic excerpt and deferred; do not fail the build here.
        log("deferred:homepage_default_is_market")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply Stellar patches on top of Kiwi Next patches")
    parser.add_argument("--chromium-src", required=True, type=Path, help="Path to Chromium src/")
    parser.add_argument(
        "--overlay-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to stellar-tablet-browser overlay root (holds .build/stellar/)",
    )
    args = parser.parse_args(argv)
    src = args.chromium_src
    if not src.is_dir():
        print(f"ERROR: chromium src not found: {src}", file=sys.stderr)
        return 2

    patch_branding_names(src)
    patch_icons(src, args.overlay_root)
    patch_disable_tcp_cdp(src)
    patch_remove_mcp_bridge(src)
    patch_homepage_default(src)
    verify(src)

    print(f"Stellar patcher: {len(RESULTS)} ok/deferred, {len(FAILURES)} failures")
    if FAILURES:
        print("Stellar patcher FAILED:", file=sys.stderr)
        for item in FAILURES:
            print(f"  {item}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
