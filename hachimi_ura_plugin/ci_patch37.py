#!/usr/bin/env python3

import re
import sys
from pathlib import Path


ERROR_PREFIX = "::error::ci_patch37:"
WARNING_PREFIX = "::warning::ci_patch37:"

BRANCH_MARKER = "// ci_patch37: install_hook_safe status reporting"
STATUS_MARKER = "// ci_patch37: downgrade-safe hook status"
MAPPING_MARKER = "// ci_patch37: diagnostic key mapping"

INSTALL_HOOK_BRANCH = """        HOOK_INSTALLED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        ura_log(
            3,
            &format!(
                "{}: hooked at 0x{:x} (interceptor, total={})",
                name,
                method_addr,
                n + 1
            ),
        );
        true
    } else {
        ura_log(
            1,
            &format!("{}: interceptor FAILED at 0x{:x} (no fallback)", name, method_addr),
        );
        false
    }
}
"""

INSTALL_HOOK_BRANCH_PATCHED = """        HOOK_INSTALLED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        ura_log(
            3,
            &format!(
                "{}: hooked at 0x{:x} (interceptor, total={})",
                name,
                method_addr,
                n + 1
            ),
        );
        if let Some(key) = hook_diag_key(name) {
            set_hook_status(key, &format!("hooked@0x{:x}", method_addr));
        }
        true
    } else {
        ura_log(
            1,
            &format!("{}: interceptor FAILED at 0x{:x} (no fallback)", name, method_addr),
        );
        if let Some(key) = hook_diag_key(name) {
            set_hook_status(key, "failed:interceptor");
        }
        false
    }
}
"""

SET_HOOK_STATUS = """fn set_hook_status(name: &str, status: &str) {
    hook_log(&format!("hook[{}] = {}", name, status));
    if let Ok(mut g) = HOOK_STATUS.lock() {
        if let Some(e) = g.iter_mut().find(|(n, _)| n == name) {
            e.1 = status.to_string();
        } else {
            g.push((name.to_string(), status.to_string()));
        }
    }
}
"""

SET_HOOK_STATUS_PATCHED = """fn set_hook_status(name: &str, status: &str) {
    if let Ok(mut g) = HOOK_STATUS.lock() {
        if let Some(e) = g.iter_mut().find(|(n, _)| n == name) {
            if status.starts_with("resolved@")
                && (e.1.starts_with("hooked@") || e.1.starts_with("failed"))
            {
                return;
            }
            e.1 = status.to_string();
        } else {
            g.push((name.to_string(), status.to_string()));
        }
    }
    hook_log(&format!("hook[{}] = {}", name, status));
}
"""


def error(message: str) -> None:
    print(f"{ERROR_PREFIX} {message}", file=sys.stderr)


def warning(message: str) -> None:
    print(f"{WARNING_PREFIX} {message}", file=sys.stderr)


def find_matching_paren(text: str, opening: int) -> int | None:
    depth = 0
    i = opening
    in_string = False
    escaped = False
    line_comment = False
    block_comment_depth = 0

    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""

        if line_comment:
            if ch == "\n":
                line_comment = False
            i += 1
            continue

        if block_comment_depth:
            if ch == "/" and nxt == "*":
                block_comment_depth += 1
                i += 2
                continue
            if ch == "*" and nxt == "/":
                block_comment_depth -= 1
                i += 2
                continue
            i += 1
            continue

        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == "/" and nxt == "/":
            line_comment = True
            i += 2
            continue

        if ch == "/" and nxt == "*":
            block_comment_depth = 1
            i += 2
            continue

        if ch == '"':
            in_string = True
            i += 1
            continue

        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i

        i += 1

    return None


def first_string_argument(args: str) -> str | None:
    match = re.match(r'\s*("(?:\\.|[^"\\])*")\s*,', args, re.DOTALL)
    if not match:
        return None
    return match.group(1)


def collect_diagnostic_mapping(source: str) -> tuple[dict[str, str], list[str]]:
    mapping_candidates: dict[str, set[str]] = {}
    warnings: list[str] = []

    for match in re.finditer(r"\binstall_hook_safe\s*\(", source):
        opening = source.find("(", match.start())
        closing = find_matching_paren(source, opening)

        if closing is None:
            warnings.append("无法匹配 install_hook_safe 调用点括号，已跳过")
            continue

        args = source[opening + 1 : closing]
        install_name = first_string_argument(args)

        if install_name is None:
            warnings.append("install_hook_safe 调用点缺少可解析的第一个字符串参数，已跳过")
            continue

        tail = source[closing + 1 :]
        tail_match = re.match(
            r"\s*;\s*set_hook_status\s*\(",
            tail,
            re.DOTALL,
        )
        if tail_match is None:
            warnings.append(
                f"install_hook_safe({install_name}) 后未紧跟可识别的 set_hook_status 调用，已跳过"
            )
            continue

        status_opening = closing + 1 + tail_match.end() - 1
        status_closing = find_matching_paren(source, status_opening)
        if status_closing is None:
            warnings.append(
                f"install_hook_safe({install_name}) 后的 set_hook_status 括号无法匹配，已跳过"
            )
            continue

        status_args = source[status_opening + 1 : status_closing]
        diagnostic_key = first_string_argument(status_args)

        if diagnostic_key is None:
            warnings.append(
                f"install_hook_safe({install_name}) 后的 set_hook_status 缺少可解析的诊断键，已跳过"
            )
            continue

        mapping_candidates.setdefault(install_name, set()).add(diagnostic_key)

    mapping: dict[str, str] = {}
    for install_name, keys in mapping_candidates.items():
        if len(keys) != 1:
            rendered = ", ".join(sorted(keys))
            warnings.append(
                f"install_hook_safe({install_name}) 对应多个诊断键 ({rendered})，已跳过"
            )
            continue
        mapping[install_name] = next(iter(keys))

    return mapping, warnings


def render_mapping_helper(mapping: dict[str, str]) -> str:
    lines = [
        MAPPING_MARKER,
        "fn hook_diag_key(name: &str) -> Option<&'static str> {",
        "    match name {",
    ]

    for install_name, diagnostic_key in sorted(mapping.items()):
        lines.append(f"        {install_name} => Some({diagnostic_key}),")

    lines.extend(
        [
            "        _ => None,",
            "    }",
            "}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    lib_rs = Path(__file__).resolve().parent / "src" / "lib.rs"

    try:
        source = lib_rs.read_text(encoding="utf-8")
    except OSError as exc:
        error(f"无法读取 {lib_rs}: {exc}")
        return 1

    markers = [
        BRANCH_MARKER in source,
        STATUS_MARKER in source,
        MAPPING_MARKER in source,
    ]

    if any(markers):
        if all(markers):
            return 0
        error("检测到 ci_patch37 部分补丁，文件状态不一致")
        return 1

    branch_count = source.count(INSTALL_HOOK_BRANCH)
    if branch_count != 1:
        error(
            "install_hook_safe 结果分支原文锚点应恰好出现一次，"
            f"实际为 {branch_count}"
        )
        return 1

    status_count = source.count(SET_HOOK_STATUS)
    if status_count != 1:
        error(
            "set_hook_status 原文锚点应恰好出现一次，"
            f"实际为 {status_count}"
        )
        return 1

    signature_count = len(
        re.findall(
            r"""unsafe\s+fn\s+install_hook_safe\s*\(\s*
                name:\s*&str\s*,\s*
                method_addr:\s*usize\s*,\s*
                handler_addr:\s*usize\s*,\s*
                orig_prologue:\s*&mut\s*\[\s*u8\s*;\s*16\s*\]\s*
            \)\s*->\s*bool\s*\{""",
            source,
            re.DOTALL | re.VERBOSE,
        )
    )
    if signature_count != 1:
        error(
            "install_hook_safe 函数签名应恰好出现一次，"
            f"实际为 {signature_count}"
        )
        return 1

    mapping, warnings = collect_diagnostic_mapping(source)
    for message in warnings:
        warning(message)

    if not mapping:
        warning("没有可靠推断出的 install_hook_safe 诊断键映射")

    helper = render_mapping_helper(mapping)

    patched = source.replace(
        INSTALL_HOOK_BRANCH,
        INSTALL_HOOK_BRANCH_PATCHED,
        1,
    )

    patched = patched.replace(
        SET_HOOK_STATUS,
        SET_HOOK_STATUS_PATCHED,
        1,
    )

    status_anchor = SET_HOOK_STATUS_PATCHED
    status_index = patched.find(status_anchor)
    if status_index < 0:
        error("无法定位已修改的 set_hook_status 插入点")
        return 1

    patched = (
        patched[:status_index]
        + helper
        + patched[status_index:]
    )

    patched = patched.replace(
        "        HOOK_INSTALLED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);\n",
        f"        {BRANCH_MARKER}\n"
        "        HOOK_INSTALLED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);\n",
        1,
    )

    patched = patched.replace(
        "fn set_hook_status(name: &str, status: &str) {\n",
        f"{STATUS_MARKER}\n"
        "fn set_hook_status(name: &str, status: &str) {\n",
        1,
    )

    try:
        lib_rs.write_text(patched, encoding="utf-8")
    except OSError as exc:
        error(f"无法写入 {lib_rs}: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
