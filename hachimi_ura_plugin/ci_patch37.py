#!/usr/bin/env python3
import re
import sys
from pathlib import Path


def main():
    path = Path(__file__).resolve().parent / "src" / "lib.rs"

    def error(message):
        print(f"::error::ci_patch37: {message}", file=sys.stderr)
        return 1

    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            s = f.read()

        if "ci_patch37" in s:
            print("ci_patch37: 已应用，跳过")
            return 0

        old_set = '''fn set_hook_status(name: &str, status: &str) {
    hook_log(&format!("hook[{}] = {}", name, status));
    if let Ok(mut g) = HOOK_STATUS.lock() {
        if let Some(e) = g.iter_mut().find(|(n, _)| n == name) {
            e.1 = status.to_string();
        } else {
            g.push((name.to_string(), status.to_string()));
        }
    }
}'''
        new_set = old_set.replace(
            "            e.1 = status.to_string();",
            '''            // ci_patch37：resolved@ 只说明地址已解析，不能覆盖同一键的安装结果。
            if status.starts_with("resolved@")
                && (e.1.starts_with("hooked@") || e.1.starts_with("failed"))
            {
                return;
            }
            e.1 = status.to_string();''',
        )

        old_tail = '''        HOOK_INSTALLED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        ura_log(3, &format!("{}: hooked at 0x{:x} (interceptor, total={})", name, method_addr, n + 1));
        true
    } else {
        ura_log(1, &format!("{}: interceptor FAILED at 0x{:x} (no fallback)", name, method_addr));
        false
    }
}'''
        signature = '''unsafe fn install_hook_safe(
    name: &str,
    method_addr: usize,
    handler_addr: usize,
    orig_prologue: &mut [u8; 16],
) -> bool {'''

        for label, anchor in (
            ("set_hook_status", old_set),
            ("install_hook_safe 签名", signature),
            ("install_hook_safe 结果分支", old_tail),
        ):
            if s.count(anchor) != 1:
                return error(f"{label} 原文锚点应恰好出现一次，实际为 {s.count(anchor)}")

        # 安装日志名与诊断键并不一定相同，例如 EventChoice 对应 event.choice。
        # 直接用 name 写入会产生两个条目；因此从调用点读取对应关系，但不改调用点。
        ident = r"[A-Za-z_][A-Za-z_0-9]*"
        literal = r'"[^"\\\r\n]*"'
        pair = re.compile(
            rf'\binstall_hook_safe\s*\(\s*(?P<name>{literal})\s*,'
            rf'\s*(?P<addr>{ident})\s*,\s*(?:{ident}::)*{ident}\s+as\s+usize\s*,'
            rf'\s*&mut\s+(?:{ident}::)*{ident}\s*,?\s*\)\s*;\s*'
            rf'set_hook_status\s*\(\s*(?P<key>{literal})\s*,\s*&format!\s*\('
            rf'\s*"resolved@0x\{{:x\}}"\s*,\s*(?P=addr)\s*,?\s*\)\s*,?\s*\)\s*;'
        )
        calls = re.compile(r"\binstall_hook_safe\s*\(")
        definition = s.index(signature) + len("unsafe fn ")
        keys = {}
        for call in calls.finditer(s):
            if call.start() == definition:
                continue
            match = pair.match(s, call.start())
            line = s.count("\n", 0, call.start()) + 1
            if not match:
                return error(f"第 {line} 行无法从给定调用形状确认诊断键，未写入文件")
            name, key = match.group("name", "key")
            if keys.setdefault(name, key) != key:
                return error(f"第 {line} 行的安装名 {name} 对应多个诊断键，未写入文件")

        if not keys:
            return error("未找到可确认诊断键的调用点，未写入文件")

        aliases = [(name, key) for name, key in sorted(keys.items()) if name != key]
        key_expr = "name"
        if aliases:
            arms = "".join(f"        {name} => {key},\n" for name, key in aliases)
            key_expr = "match name {\n" + arms + "        _ => name,\n    }"

        # 只有实际调用了拦截器才记录其结果；零地址和预算拒绝不冒充拦截器失败。
        new_signature = signature + "\n    let status_key = " + key_expr + ";"
        new_tail = old_tail.replace(
            "        true\n",
            '        set_hook_status(status_key, &format!("hooked@0x{:x}", method_addr));\n'
            "        true\n",
        ).replace(
            "        false\n",
            '        set_hook_status(status_key, "failed:interceptor");\n'
            "        false\n",
        )
        s = s.replace(old_set, new_set).replace(signature, new_signature).replace(old_tail, new_tail)
        with path.open("w", encoding="utf-8", newline="") as f:
            f.write(s)
    except (OSError, UnicodeError) as exc:
        return error(str(exc))

    print("ci_patch37: 已更新安装结果与状态覆盖规则")
    return 0


if __name__ == "__main__":
    sys.exit(main())