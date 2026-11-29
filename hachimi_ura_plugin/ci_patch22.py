#!/usr/bin/env python3
"""CI 侧补丁 22：本局马娘不在 umaDB 时，用「帧 umaId 临时重映射」兜底，避免整局不接管。

现场（2026-11-29 15:39，游戏 2.33.2，第一年外出只 1 次的这一局）：

    /api/ai/matsuri  state=2  weights 全 null  hits=0
    last_error: decide: handle_frame: 校验失败 umaDB.json/107501: 未找到该 ID（可能需要更新数据）
    /api/ai/status   failed=4, decided=0
    /api/ai/weightcalls  hits=6，但返回全是原值 10/20/0（闭环没接管）

也就是：matsuri 引擎在 `handle_frame` 的校验阶段就把这一局否了 —— 本局马娘
`umaId=107501` 不在内嵌 `umaDB.json` 里（那份表只收到旧马）。后果是
`MT_STATE=2`、`MT_W` 全 null，`GetBaseWeight` 一路返回原值，游戏按原版
omakase 跑（所以第一年只外出 1 次，AI 的「友人外出 4 次」根本没机会表达）。

修法（最小、可回滚）：
  decide 返回 `Err` 且错误里含 `umaDB.json/` 时，把帧 JSON 里第一个
  `"umaId":<N>` 临时改成 `100101`（umaDB 里必定存在的初始马）再算一次。
  只影响 sim 里的「成长率/初始值」估计，不改帧的其余字段，也不碰游戏内存。
  重试成功会打 `★ uma_remap` 到 ura.log，`/api/ai/matsuri` 随即能出权重。

为什么不用「补 umaDB 条目」：真实成长率要读 master.mdb 的 chara_data 再算，
CI 期没有 mdb；而成长率只影响属性收益的倍率，不影响羁绊/稽古/比赛的相对排序，
先用近似 id 兜底，等 data-distill 管线能带上该马的数据再补真条目。
"""

import sys

PATH = "src/lib.rs"

HELPER_ANCHOR = "const MT_SUPPRESS_WEIGHT: i32 = -50_000;"

HELPER = r'''
/// ★ ci_patch22：把帧 JSON 里第一个 `"umaId":N` 换成 `new_id`。
/// 只在 umaDB 缺本局马娘时用于兜底（引擎按 id 查成长率/初始值）。
fn mt_remap_uma_id(frame: &str, new_id: i32) -> String {
    if let Some(pos) = frame.find("\"umaId\":") {
        let start = pos + "\"umaId\":".len();
        let rest = &frame[start..];
        let end = match rest.find(|c: char| !c.is_ascii_digit()) {
            Some(e) => e,
            None => rest.len(),
        };
        if end > 0 {
            let mut out = String::with_capacity(frame.len() + 8);
            out.push_str(&frame[..start]);
            out.push_str(&new_id.to_string());
            out.push_str(&frame[start + end..]);
            return out;
        }
    }
    frame.to_string()
}
'''

BLOCK_A_OLD = r'''    let decision = match matsuri_bridge::decide(&frame) {
        Ok(d) => d,
        Err(e) => {
            MT_STATE.store(2, Release);
            mt_set_err(format!("decide: {e}"));
            if peek_turn >= 0 {
                MT_ATTEMPTED_TURN.store(peek_turn, Release);
                MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
            }
            return;
        }
    };'''

BLOCK_A_NEW = r'''    let decision = match matsuri_bridge::decide(&frame) {
        Ok(d) => d,
        Err(e) => {
            // ★ ci_patch22：umaDB 缺本局马娘 → 帧 umaId 临时换成 100101 重试一次
            let e_str = format!("{e}");
            if e_str.contains("umaDB.json/") {
                let frame2 = mt_remap_uma_id(&frame, 100101);
                unsafe {
                    ura_log(
                        1,
                        &format!("★ uma_remap: umaDB 缺本局马娘，帧 umaId→100101 重试（{e_str}）"),
                    );
                }
                match matsuri_bridge::decide(&frame2) {
                    Ok(d) => d,
                    Err(e2) => {
                        MT_STATE.store(2, Release);
                        mt_set_err(format!("decide: {e2}"));
                        if peek_turn >= 0 {
                            MT_ATTEMPTED_TURN.store(peek_turn, Release);
                            MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
                        }
                        return;
                    }
                }
            } else {
                MT_STATE.store(2, Release);
                mt_set_err(format!("decide: {e}"));
                if peek_turn >= 0 {
                    MT_ATTEMPTED_TURN.store(peek_turn, Release);
                    MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
                }
                return;
            }
        }
    };'''

BLOCK_B_OLD = r'''    let decision = match matsuri_bridge::decide(&frame) {
        Ok(d) => d,
        Err(e) => {
            MT_STATE.store(2, Release);
            mt_set_err(format!("decide: {e}"));
            if eff_turn >= 0 {
                MT_ATTEMPTED_TURN.store(eff_turn, Release);
                MT_ATTEMPTED_HASH.store(eff_hash, Release);
                MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
            }
            return;
        }
    };'''

BLOCK_B_NEW = r'''    let decision = match matsuri_bridge::decide(&frame) {
        Ok(d) => d,
        Err(e) => {
            // ★ ci_patch22：umaDB 缺本局马娘 → 帧 umaId 临时换成 100101 重试一次
            let e_str = format!("{e}");
            if e_str.contains("umaDB.json/") {
                let frame2 = mt_remap_uma_id(&frame, 100101);
                unsafe {
                    ura_log(
                        1,
                        &format!("★ uma_remap: umaDB 缺本局马娘，帧 umaId→100101 重试（{e_str}）"),
                    );
                }
                match matsuri_bridge::decide(&frame2) {
                    Ok(d) => d,
                    Err(e2) => {
                        MT_STATE.store(2, Release);
                        mt_set_err(format!("decide: {e2}"));
                        if eff_turn >= 0 {
                            MT_ATTEMPTED_TURN.store(eff_turn, Release);
                            MT_ATTEMPTED_HASH.store(eff_hash, Release);
                            MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
                        }
                        return;
                    }
                }
            } else {
                MT_STATE.store(2, Release);
                mt_set_err(format!("decide: {e}"));
                if eff_turn >= 0 {
                    MT_ATTEMPTED_TURN.store(eff_turn, Release);
                    MT_ATTEMPTED_HASH.store(eff_hash, Release);
                    MT_ATTEMPTED_AT.store(wb_now_ms(), Release);
                }
                return;
            }
        }
    };'''


def _fail(msg: str) -> int:
    print(f"::error::ci_patch22: {msg}")
    return 1


def main() -> int:
    s = open(PATH, encoding="utf-8").read()
    before = len(s)

    if s.count(HELPER_ANCHOR) != 1:
        return _fail(f"MT_SUPPRESS_WEIGHT anchor count={s.count(HELPER_ANCHOR)}")
    s = s.replace(HELPER_ANCHOR, HELPER_ANCHOR + "\n" + HELPER, 1)

    if s.count(BLOCK_A_OLD) != 1:
        return _fail(f"decide block A (peek_turn) count={s.count(BLOCK_A_OLD)}")
    s = s.replace(BLOCK_A_OLD, BLOCK_A_NEW, 1)

    if s.count(BLOCK_B_OLD) != 1:
        return _fail(f"decide block B (eff_turn) count={s.count(BLOCK_B_OLD)}")
    s = s.replace(BLOCK_B_OLD, BLOCK_B_NEW, 1)

    open(PATH, "w", encoding="utf-8").write(s)
    print(f"patched {PATH}: {before} -> {len(s)} bytes")

    for needle in ("fn mt_remap_uma_id", "uma_remap:", "umaDB.json/"):
        hits = sum(1 for line in s.splitlines() if needle in line)
        print(f"  {needle}: {hits}")
        if hits == 0:
            return _fail(f"补丁后仍缺 {needle}")

    print("ci_patch22: all anchors ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())