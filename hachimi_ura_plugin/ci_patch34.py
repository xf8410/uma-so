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
            return 0
        n1 = s.count(A1)
        if n1 > 1 or s.count(A2) != 1:
            return fail('push anchors changed')
        if n1 == 1:
            s = s.replace(A1, N1, 1)
        s = s.replace(A2, N2, 1)
        anchors = ['    let active_limit: usize = if unified_10slot { 10 } else { 5 };',
                   '    let best_slot = mt_slot(decision.chosen_tag);',
                   '    let best_is_non_train = matches!(best_slot, Some(10..=14));',
                   '    for i in 0..MT_W.len() {\n        MT_W[i].store(next_w[i], Release);']
        if any(s.count(k) != 1 for k in anchors):
            return fail('exclusive weights: publication anchors changed')
        a, b, c, d = [s.index(k) for k in anchors]
        if not a < b < c < d:
            return fail('exclusive weights: unexpected publication block')
        s = s[:a+len(anchors[0])] + '\n' + s[b:c+len(anchors[2])] + '''
    let Some(slot) = best_slot.filter(|_| best_is_train || best_is_non_train) else {
        MT_STATE.store(0, Release);
        MT_CHOSEN_TAG.store(-1, Release);
        mt_set_err(format!("unmapped or inactive AI action: {}", decision.chosen_tag));
        return;
    };
    let mut next_w = [MT_SUPPRESS_WEIGHT; 15];
    next_w[slot] = MT_BEST_WEIGHT;

''' + s[d:]
        path.write_text(s, encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return fail("读写 %s 失败：%s" % (path, exc))
    print("ci_patch34: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())