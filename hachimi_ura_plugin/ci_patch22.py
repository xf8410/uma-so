#!/usr/bin/env python3
"""CI 侧补丁 22：本局马娘不在 umaDB 时，用「帧 umaId 临时重映射」兜底，避免整局不接管。

现场（2026-11-29 15:39，游戏 2.33.2）：

    /api/ai/matsuri  state=2  weights 全 null  hits=0
    last_error: decide: handle_frame: 校验失败 umaDB.json/107501: 未找到该 ID（可能需要更新数据）
    /api/ai/status   failed=4, decided=0
    /api/ai/weightcalls  hits=6，但返回全是原值 10/20/0（闭环没接管）

引擎在 `handle_frame` 的校验阶段就把这一局否了 —— 本局马娘 `umaId=107501`
不在内嵌 `umaDB.json` 里（那份表只收到旧马）。于是 `MT_STATE=2`、`MT_W` 全 null，
`GetBaseWeight` 一路返回原值，游戏按原版 omakase 跑（所以第一年只外出 1 次）。

修法：在 `matsuri_bridge::decide()` 的 `handle_frame` 失败分支里，若错误含
`umaDB.json/`，把帧 JSON 里第一个 `"umaId":N` 临时改成 `100101`（umaDB 必定存在的
初始马）再算一次。只影响 sim 的成长率/初始值估计，不改帧其它字段，不碰游戏内存；
重试成功则照常返回 TurnDecision，`/api/ai/matsuri` 立刻能出权重。

为什么打在 bridge 而不是 lib：`decide` / `decide_advice` / `decide_event` 都从这里
进引擎，一处兜底覆盖全部调用方；lib 里那两处 decide 调用点不必重复改。
"""

import sys

PATH_BRIDGE = "src/matsuri_bridge.rs"

HELPER = r'''/// ★ ci_patch22：把帧 JSON 里第一个 `"umaId":N` 换成 `new_id`。
/// 只在 umaDB 缺本局马娘时用于兜底（引擎按 id 查成长率/初始值）。
fn remap_uma_id(frame: &str, new_id: i32) -> Option<String> {
    let pos = frame.find("\"umaId\":")?;
    let start = pos + "\"umaId\":".len();
    let rest = &frame[start..];
    let end = rest.find(|c: char| !c.is_ascii_digit())?;
    if end == 0 {
        return None;
    }
    let mut out = String::with_capacity(frame.len() + 8);
    out.push_str(&frame[..start]);
    out.push_str(&new_id.to_string());
    out.push_str(&frame[start + end..]);
    Some(out)
}

'''

ANCHOR = "/// 喂一帧（`thisTurn.json` 原文）并做本回合决策\npub fn decide(frame_json: &str) -> Result<TurnDecision, String> {"

OLD = r'''    let t0 = Instant::now();
    let out = match bridge.session.handle_frame(frame_json) {
        Ok(out) => out,
        Err(e) => {
            bridge.failed += 1;
            let detail = format!("{e:#}");
            bridge.last_error = detail.clone();
            return Err(format!("handle_frame: {detail}"));
        }
    };'''

NEW = r'''    let t0 = Instant::now();
    let out = match bridge.session.handle_frame(frame_json) {
        Ok(out) => out,
        Err(e) => {
            // ★ ci_patch22：umaDB 缺本局马娘（如 107501）→ 帧 umaId 临时改 100101 重试一次，
            // 只影响 sim 的成长率估计，不碰游戏内存。
            let detail = format!("{e:#}");
            if detail.contains("umaDB.json/") {
                if let Some(retry_frame) = remap_uma_id(frame_json, 100101) {
                    eprintln!("★ uma_remap: umaDB 缺本局马娘，帧 umaId→100101 重试（{detail}）");
                    match bridge.session.handle_frame(&retry_frame) {
                        Ok(out) => out,
                        Err(e2) => {
                            bridge.failed += 1;
                            let detail2 = format!("{e2:#}");
                            bridge.last_error = detail2.clone();
                            return Err(format!("handle_frame: {detail2}"));
                        }
                    }
                } else {
                    bridge.failed += 1;
                    bridge.last_error = detail.clone();
                    return Err(format!("handle_frame: {detail}"));
                }
            } else {
                bridge.failed += 1;
                bridge.last_error = detail.clone();
                return Err(format!("handle_frame: {detail}"));
            }
        }
    };'''


def _fail(msg: str) -> int:
    print(f"::error::ci_patch22: {msg}")
    return 1


def main() -> int:
    s = open(PATH_BRIDGE, encoding="utf-8").read()
    before = len(s)

    if s.count(ANCHOR) != 1:
        return _fail(f"decide() anchor count={s.count(ANCHOR)}")
    s = s.replace(ANCHOR, HELPER + ANCHOR, 1)

    if s.count(OLD) != 1:
        return _fail(f"handle_frame block anchor count={s.count(OLD)}")
    s = s.replace(OLD, NEW, 1)

    open(PATH_BRIDGE, "w", encoding="utf-8").write(s)
    print(f"patched {PATH_BRIDGE}: {before} -> {len(s)} bytes")

    for needle in ("fn remap_uma_id", "uma_remap:", "umaDB.json/"):
        hits = sum(1 for line in s.splitlines() if needle in line)
        print(f"  {needle}: {hits}")
        if hits == 0:
            return _fail(f"补丁后仍缺 {needle}")

    print("ci_patch22: all anchors ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())