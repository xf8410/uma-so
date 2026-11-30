#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ci_patch26 —— 接入重构收敛层（第 1 步：只挂模块，不改行为）

本步只做一件事：在 `src/lib.rs` 顶部挂上 5 个新模块，让 CI 真正编译它们：

    mod signal_guard;    信号处置：sigaction 保存/转发 + 同线程恢复窗口 + 冷却
    mod ffi_guard;       panic 隔离 + 原函数必调 + 定长日志环 + 采样
    mod inflight;        跨回调请求配对（有界表 + 身份随数据）
    mod hook_registry;   拦截器注册表 + 安装预算 + 页权限自检
    mod layout;          字段布局描述表 + 带界解码（替代裸偏移）

为什么先只挂模块：这 5 个文件是纯新增、零外部依赖（只用 std + libc），
先让它们进编译流水线，把语法/类型/平台 ABI 的坑在小提交里打掉；
行为替换放到下一步（ci_patch27），那一步才动 lib.rs 的调用点。

回滚：删掉本文件并回退 ci_patch25.py 末尾的串联即可，lib.rs 不受影响。
"""

import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent / "src" / "lib.rs"

MODS = ["signal_guard", "ffi_guard", "inflight", "hook_registry", "layout"]

ANCHOR = "mod ui_rename;\n"


def fail(msg):
    print("::error::ci_patch26: " + msg)
    return 1


def main():
    if not LIB.exists():
        return fail("找不到 src/lib.rs")

    # 模块文件必须真的在
    src_dir = LIB.parent
    missing = [m for m in MODS if not (src_dir / (m + ".rs")).exists()]
    if missing:
        return fail("缺少模块文件: " + ", ".join(m + ".rs" for m in missing))

    s = LIB.read_text(encoding="utf-8")
    before = len(s)

    if "mod signal_guard;" in s:
        print("ci_patch26: 已挂载，跳过")
        return 0

    if s.count(ANCHOR) != 1:
        return fail("锚点 mod ui_rename; 命中 %d 次（应为 1）" % s.count(ANCHOR))

    add = ANCHOR + (
        "// \u2605 ci_patch26: \u91cd\u6784\u6536\u655b\u5c42\uff08\u7eaf\u65b0\u589e\u6a21\u5757\uff0c\u89c1 REFACTOR_README.md\uff09\n"
        + "".join("mod %s;\n" % m for m in MODS)
    )
    s = s.replace(ANCHOR, add, 1)

    for m in MODS:
        if ("mod %s;" % m) not in s:
            return fail("模块声明写入失败: " + m)

    LIB.write_text(s, encoding="utf-8")
    print("ci_patch26: OK  lib.rs %d -> %d 字符，挂载 %s" % (before, len(s), ",".join(MODS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
