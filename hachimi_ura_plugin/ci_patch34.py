#!/usr/bin/env python3
import sys
from pathlib import Path


A1 = "        push_to_app(&init_summary);"
N1 = """        let _ = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            push_to_app(&init_summary);
        }));"""

A2 = "            push_to_app(&summary);"
N2 = """            // ci_patch34: 捕获循环推送中的 panic。
            let _ = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                push_to_app(&summary);
            }));"""


def fail(message):
    print("::error::ci_patch34: " + message, file=sys.stderr)
    return 1


def main():
    path = Path("src/lib.rs")
    try:
        s = path.read_text(encoding="utf-8")
        if "ci_patch34" in s:
            print("ci_patch34: 已应用，跳过")
            return 0

        # ci_patch12 将轮询改为默认关闭，并删除了初始推送，因此该锚点可以缺失。
        n1 = s.count(A1)
        if n1 > 1:
            return fail("初始推送锚点命中 %d 次" % n1)

        n2 = s.count(A2)
        if n2 != 1:
            return fail("循环推送锚点命中 %d 次" % n2)

        if n1 == 1:
            s = s.replace(A1, N1, 1)
        s = s.replace(A2, N2, 1)
        path.write_text(s, encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return fail("读写 %s 失败：%s" % (path, exc))

    print("ci_patch34: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())