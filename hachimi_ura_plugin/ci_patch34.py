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
        if "ci_patch34" in s and "let mut next_w = [MT_SUPPRESS_WEIGHT; 15];" in s:
            print("ci_patch34: 已应用，跳过")
            return 0

        n1 = s.count(A1)
        if n1 > 1:
            return fail("初始推送锚点命中 %d 次" % n1)
        if s.count(A2) != 1:
            return fail("循环推送锚点不唯一")
        if n1 == 1:
            s = s.replace(A1, N1, 1)
        s = s.replace(A2, N2, 1)

        start = '    let has_act_cand = decision\n'
        end = '    for i in 0..MT_W.len() {\n        MT_W[i].store(next_w[i], Release);'
        if s.count(start) != 1 or s.count(end) != 1:
            return fail('exclusive weights: decision publication anchors changed')
        a, b = s.index(start), s.index(end)
        if a >= b or 'let best_slot = mt_slot(decision.chosen_tag);' not in s[a:b]:
            return fail('exclusive weights: unexpected decision publication block')
        s = s[:a] + '''    let mut next_w = [MT_SUPPRESS_WEIGHT; 15];
    let Some(slot) = mt_slot(decision.chosen_tag).filter(|&i| i < next_w.len()) else {
        MT_STATE.store(0, Release);
        MT_CHOSEN_TAG.store(-1, Release);
        mt_set_err(format!("unmapped AI action: {}", decision.chosen_tag));
        return;
    };
    next_w[slot] = MT_BEST_WEIGHT;

''' + s[b:]
        path.write_text(s, encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return fail("读写 %s 失败：%s" % (path, exc))

    print("ci_patch34: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())