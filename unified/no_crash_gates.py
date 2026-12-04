#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unified/no_crash_gates.py —— 「不能闪退」的硬门禁。

闪退不是玄学，这个仓的历史崩溃能归成四类，每类都有可断言的代码痕迹：

| 崩法（见 BUILD_NOTE.md / RUNTIME_FAULTS_LOG.md） | 代码痕迹 | 本门禁 |
|---|---|---|
| panic 穿过 extern "C" → 宿主 abort | `panic = "unwind"` 被改成 abort；hook 没走 `hook_guard!` | G1 G2 G5 |
| 空指针/野对象读 → SIGSEGV | 没有 signal_guard；或它把 SIGABRT 也劫持了 | G3 G4 G9 |
| 标题画面就动游戏内存 → 反复闪退 | worker 没有活跃门（`MT_LAST_HIT`） | G6 |
| 拿到已释放/被复用的 Character | 没有 klass 名硬校验（`WorkSingleModeCharaData`） | G7 |
| 同一 route 注册两次 → 路由表 panic | 重复字符串字面量 | G8 |

用法：
    python3 unified/no_crash_gates.py                 # 全部门禁
    python3 unified/no_crash_gates.py --strict-route   # 路由重复也算 FAIL
    python3 unified/no_crash_gates.py --json out.json  # 给 workflow 拼 MANIFEST

退出码：0 = 无 FAIL；1 = 有 FAIL（CI 应当停在这里，不要出产物）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PLUGIN = ROOT / "hachimi_ura_plugin"
SRC = PLUGIN / "src"
LIB = SRC / "lib.rs"
CARGO = PLUGIN / "Cargo.toml"

results: list[dict] = []


def add(gid: str, level: str, title: str, detail: str) -> None:
    results.append({"id": gid, "level": level, "title": title, "detail": detail})
    print("%-5s %-6s %-34s %s" % (gid, level, title, detail))


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def count(text: str, needle: str) -> int:
    return text.count(needle)


def g1_panic_strategy(cargo: str) -> None:
    m = re.search(r"(?m)^\s*panic\s*=\s*\"(\w+)\"", cargo)
    if not m:
        add("G1", "FAIL", "release panic 策略", "Cargo.toml 没有 [profile.release] panic 设置（默认 unwind，但请显式写死）")
        return
    strat = m.group(1)
    if strat == "unwind":
        add("G1", "PASS", "release panic 策略", "panic = \"unwind\"（panic 可被 catch_unwind 截住）")
    else:
        add("G1", "FAIL", "release panic 策略", "panic = \"%s\"：panic 直接 abort 进程，等于每崩必闪退" % strat)


def g2_no_abort_api(lib: str) -> None:
    hits = count(lib, "std::process::abort") + count(lib, "process::abort(")
    if hits:
        add("G2", "FAIL", "不得主动 abort", "lib.rs 里 %d 处 process::abort" % hits)
    else:
        add("G2", "PASS", "不得主动 abort", "无 process::abort")


def g3_signal_guard_cooldown() -> None:
    p = SRC / "signal_guard.rs"
    text = read(p)
    if not text:
        add("G3", "FAIL", "SIGSEGV 兜底模块", "源码里没有 signal_guard.rs")
        return
    m = re.search(r"COOLDOWN[^=]*=\s*Duration::from_secs\((\d+)\)", text)
    secs = int(m.group(1)) if m else -1
    if secs >= 300:
        add("G3", "PASS", "SIGSEGV 兜底冷却", "COOLDOWN=%ds（≥300s，崩溃循环不会刷屏拖死）" % secs)
    elif secs > 0:
        add("G3", "WARN", "SIGSEGV 兜底冷却", "COOLDOWN=%ds 偏短，历史结论是 60s 会持续刷屏，建议 600" % secs)
    else:
        add("G3", "WARN", "SIGSEGV 兜底冷却", "没找到 COOLDOWN 常量，请确认信号兜底仍启用")


def g4_signal_scope() -> None:
    text = read(SRC / "signal_guard.rs")
    if not text:
        return
    bad = count(text, "SIGABRT") + count(text, "SIGFPE")
    if bad:
        add("G4", "FAIL", "信号劫持范围", "出现 SIGABRT/SIGFPE %d 处：劫持它们会吞掉真正的断言失败" % bad)
    else:
        add("G4", "PASS", "信号劫持范围", "只接管 SIGSEGV/SIGBUS")


def g5_hook_guard(lib: str) -> None:
    n = count(lib, "hook_guard!")
    cy = count(read(SRC / "ffi_guard.rs"), "catch_unwind")
    if n > 0:
        add("G5", "PASS", "hook 走 hook_guard!", "宏调用 %d 处；ffi_guard 内 catch_unwind %d 处" % (n, cy))
    else:
        add("G5", "FAIL", "hook 走 hook_guard!", "lib.rs 里 0 处 hook_guard!：观测逻辑 panic 会直接穿过 extern \"C\"")
    # 裸 catch_unwind 包住原函数调用的老写法
    bare = len(re.findall(r"catch_unwind\([^)]{0,200}\)\s*\.\s*is_err\(\)", lib))
    add("G5b", "INFO", "裸 catch_unwind 计数", "%d 处 is_err() 式判定（多为观测专用，可接受）" % bare)


def g6_worker_gate(lib: str) -> None:
    if count(lib, "MT_LAST_HIT"):
        add("G6", "PASS", "worker 活跃门", "MT_LAST_HIT 存在：标题画面/结算界面 worker 不动游戏内存")
    else:
        add("G6", "FAIL", "worker 活跃门", "缺 MT_LAST_HIT：worker 会在标题画面动内存 → 历史「3 分钟一崩」")
    if count(lib, "matsuri-worker"):
        add("G6b", "PASS", "worker 线程名", "matsuri-worker 具名线程存在")
    else:
        add("G6b", "WARN", "worker 线程名", "未找到 matsuri-worker 具名线程，排查难")


def g7_chara_check(lib: str) -> None:
    if count(lib, "WorkSingleModeCharaData"):
        add("G7", "PASS", "Character 类校验", "读字段前校验 klass 名，挡住已释放/被复用对象")
    else:
        add("G7", "FAIL", "Character 类校验", "缺 WorkSingleModeCharaData 校验：野指针读 → SIGSEGV")


ROUTE_RE = re.compile(r"\"(/(?:api|debug|summary|health|dump|selftest)[A-Za-z0-9_/{}.-]*)\"")


def g8_route_dup(lib: str, strict: bool) -> None:
    seen: dict[str, int] = {}
    for m in ROUTE_RE.finditer(lib):
        seen[m.group(1)] = seen.get(m.group(1), 0) + 1
    dups = {k: v for k, v in seen.items() if v > 1}
    if not dups:
        add("G8", "PASS", "端点重复注册", "%d 个端点路径，无重复字面量" % len(seen))
        return
    detail = ", ".join("%s×%d" % (k, v) for k, v in sorted(dups.items())[:12])
    add("G8", "FAIL" if strict else "WARN", "端点重复注册",
        "%d 个路径出现多次：%s（可能是客户端拼 URL + 服务端注册，也可能真的重复注册）"
        % (len(dups), detail))


def g9_signal_module_wired(lib: str) -> None:
    if "mod signal_guard;" in lib:
        uses = count(lib, "signal_guard::")
        add("G9", "PASS" if uses else "WARN", "signal_guard 接入",
            "已声明，调用点 %d 处%s" % (uses, "" if uses else "（声明了但没调用，等于没兜底）"))
    else:
        add("G9", "FAIL", "signal_guard 接入", "lib.rs 没有 mod signal_guard;")


def g10_panic_macros(lib: str) -> None:
    n_panic = count(lib, "panic!(")
    n_unreach = count(lib, "unreachable!(")
    n_todo = count(lib, "todo!(") + count(lib, "unimplemented!(")
    n_unwrap = count(lib, ".unwrap()")
    add("G10", "INFO", "panic 型宏用量", "panic!=%d unreachable!=%d todo/unimpl=%d .unwrap()=%d"
        % (n_panic, n_unreach, n_todo, n_unwrap))
    if n_todo:
        add("G10b", "WARN", "未实现的占位宏", "todo!/unimplemented! %d 处：一旦走到必崩" % n_todo)


def g11_thread_rule(lib: str) -> None:
    if "Data::init" in lib:
        add("G11", "INFO", "Data::init 位置", "lib.rs 引用 Data::init %d 处（历史要求：不得在渲染线程解析 7.3MB）"
            % count(lib, "Data::init"))
    else:
        add("G11", "INFO", "Data::init 位置", "未引用")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict-route", action="store_true")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()

    if not LIB.is_file():
        print("::error::no_crash_gates: 找不到 %s" % LIB)
        return 1

    lib = read(LIB)
    cargo = read(CARGO)

    print("%-5s %-6s %-34s %s" % ("GATE", "LEVEL", "CHECK", "DETAIL"))
    print("-" * 112)
    g1_panic_strategy(cargo)
    g2_no_abort_api(lib)
    g3_signal_guard_cooldown()
    g4_signal_scope()
    g5_hook_guard(lib)
    g6_worker_gate(lib)
    g7_chara_check(lib)
    g8_route_dup(lib, a.strict_route)
    g9_signal_module_wired(lib)
    g10_panic_macros(lib)
    g11_thread_rule(lib)

    fails = [r for r in results if r["level"] == "FAIL"]
    warns = [r for r in results if r["level"] == "WARN"]
    print("-" * 112)
    print("PASS=%d  WARN=%d  FAIL=%d" % (
        len([r for r in results if r["level"] == "PASS"]), len(warns), len(fails)))
    for r in fails:
        print("::error::no_crash_gates: %s %s —— %s" % (r["id"], r["title"], r["detail"]))

    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())