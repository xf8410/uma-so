#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ci_patch34 —— push 循环里的推送调用加 panic 隔离（第 9 步）

push_loop 是每 N 秒跑一次的常驻线程，push_to_app() 负责序列化 JSON 并写 TCP 到
悬浮窗 App。这个函数没有任何 panic 守卫：

    loop {
        std::thread::sleep(interval);
        let summary = read_summary();      // 内部有 catch_unwind
        ...
        push_to_app(&summary);             // <- 裸调用
    }

一旦它 panic（TcpStream 写、format!、锁），整个 push 线程直接退出。表现是悬浮窗
数据停在最后一帧，而且插件不会自己恢复——只能重启游戏。

本步只把两处调用包进 catch_unwind：单次推送失败丢这一帧，线程继续跑。
"""

import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent / "src" / "lib.rs"

A1 = "        push_to_app(&init_summary);"
N1 = "        // ★ ci_patch34: push_to_app 里是 TCP 写 + 序列化，panic 会直接杀掉 push 线程；\n        //   push 线程一死，悬浮窗就再也不更新，且没有任何自愈路径。\n        let _ = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {\n            push_to_app(&init_summary);\n        }));"
A2 = "            push_to_app(&summary);"
N2 = "            // ★ ci_patch34: 同上，单次推送 panic 只丢这一帧，不杀线程\n            let _ = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {\n                push_to_app(&summary);\n            }));"


def fail(msg):
    print("::error::ci_patch34: " + msg)
    return 1


def main():
    if not LIB.exists():
        return fail("找不到 src/lib.rs")
    s = LIB.read_text(encoding="utf-8")
    before = len(s)

    if "ci_patch34" in s:
        print("ci_patch34: 已应用，跳过")
        return 0

    if s.count(A1) != 1:
        return fail("初始推送锚点命中 %d 次" % s.count(A1))
    s = s.replace(A1, N1, 1)

    if s.count(A2) != 1:
        return fail("循环推送锚点命中 %d 次" % s.count(A2))
    s = s.replace(A2, N2, 1)

    if s.count("push_to_app(&") != 2:
        return fail("push_to_app 调用点数量异常: %d" % s.count("push_to_app(&"))
    if s.count("ci_patch34") != 2:
        return fail("守卫未全部落地")

    LIB.write_text(s, encoding="utf-8")
    print("ci_patch34: OK  lib.rs %d -> %d 字符（push 调用加 panic 隔离）" % (before, len(s)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
