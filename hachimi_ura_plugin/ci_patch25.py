#!/usr/bin/env python3
"""CI 侧补丁 25：把 cfg_source / cfg_digest / cfg_file_digest 暴露到 /api/ai/status。

ci_patch24 让 `matsuri_config.toml` / `distilled.toml` 支持运行期 overlay 了，但只能靠
`ura.log` 的 init 记录或看权重变化来判断"到底吃上没吃上"。本补丁把三个字段放进 status：

    cfg_source       "embedded" | "overlay"   ← 本次 session 实际装载来源
    cfg_digest       已装载的那份配置指纹
    cfg_file_digest  磁盘上当前指纹（和上面不等 = 有覆盖在等下一回合重建）

实现全在 `src/matsuri_bridge.rs`（patch24 已经把 overlay 读入逻辑放进去了）：
  1. 新增 `CFG_SOURCE: AtomicU8` + `MT_LOADED_DIGEST: AtomicU64` + `pub fn cfg_source()`
  2. `init()` 里解析完 overlay 立刻记录来源与指纹
  3. `status_json()` 的 ready 分支 format 串与参数各加三项
"""

import sys

PATH_BRIDGE = "src/matsuri_bridge.rs"

ANCHOR_FN = "pub fn config_digest() -> u64 {"

FN_NEW = '''static CFG_SOURCE: std::sync::atomic::AtomicU8 = std::sync::atomic::AtomicU8::new(0);
/// 本次 session 装载时的配置指纹（供 status 对比磁盘最新值）
static MT_LOADED_DIGEST: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// 本次 init 实际装载的配置来源：0 = 内嵌，1 = overlay
pub fn cfg_source() -> &'static str {
    if CFG_SOURCE.load(std::sync::atomic::Ordering::Relaxed) == 1 {
        "overlay"
    } else {
        "embedded"
    }
}

pub fn config_digest() -> u64 {'''

STORE_OLD = '''    let mut mat_cfg = MatsuriConfig::parse(MATSURI_CFG, cfg_overlay.as_deref())
        .map_err(|e| format!("MatsuriConfig::parse: {e}"))?;'''

STORE_NEW = '''    // ★ ci_patch25：记录本次实际装载来源与指纹，供 /api/ai/status 判断
    CFG_SOURCE.store(
        if cfg_overlay.is_some() { 1 } else { 0 },
        std::sync::atomic::Ordering::Relaxed,
    );
    MT_LOADED_DIGEST.store(config_digest(), std::sync::atomic::Ordering::Relaxed);
    let mut mat_cfg = MatsuriConfig::parse(MATSURI_CFG, cfg_overlay.as_deref())
        .map_err(|e| format!("MatsuriConfig::parse: {e}"))?;'''

FMT_OLD = '''"advice_search":{},"event_search":{},"distilled":{},"last_elapsed_ms":{}'''

FMT_NEW = '''"advice_search":{},"event_search":{},"distilled":{},"cfg_source":"{}","cfg_digest":{},"cfg_file_digest":{},"last_elapsed_ms":{}'''

ARG_OLD = '''                b.distilled_loaded,
                b.last_elapsed_ms,'''

ARG_NEW = '''                b.distilled_loaded,
                cfg_source(),
                MT_LOADED_DIGEST.load(std::sync::atomic::Ordering::Relaxed),
                config_digest(),
                b.last_elapsed_ms,'''


def _fail(msg: str) -> int:
    print(f"::error::ci_patch25: {msg}")
    return 1


def main() -> int:
    s = open(PATH_BRIDGE, encoding="utf-8").read()
    before = len(s)

    if s.count(ANCHOR_FN) != 1:
        return _fail(f"config_digest anchor count={s.count(ANCHOR_FN)}")
    s = s.replace(ANCHOR_FN, FN_NEW, 1)

    if s.count(STORE_OLD) != 1:
        return _fail(f"parse anchor count={s.count(STORE_OLD)}")
    s = s.replace(STORE_OLD, STORE_NEW, 1)

    if s.count(FMT_OLD) != 1:
        return _fail(f"status format anchor count={s.count(FMT_OLD)}")
    s = s.replace(FMT_OLD, FMT_NEW, 1)

    if s.count(ARG_OLD) != 1:
        return _fail(f"status args anchor count={s.count(ARG_OLD)}")
    s = s.replace(ARG_OLD, ARG_NEW, 1)

    open(PATH_BRIDGE, "w", encoding="utf-8").write(s)
    print(f"patched {PATH_BRIDGE}: {before} -> {len(s)} bytes")

    for needle in ("pub fn cfg_source", "MT_LOADED_DIGEST", "cfg_file_digest", "cfg_source()"):
        hits = sum(1 for line in s.splitlines() if needle in line)
        print(f"  {needle}: {hits}")
        if hits == 0:
            return _fail(f"补丁后仍缺 {needle}")

    print("ci_patch25: all anchors ok")
    return 0


def _chain_26(rc: int) -> int:
    """ci_patch26（挂载重构收敛层）串在本步之后，保持 workflow 的 patch 列表不变。"""
    if rc != 0:
        return rc
    import os, runpy
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ci_patch26.py")
    if not os.path.exists(p):
        print("::warning::ci_patch26.py 不存在，跳过")
        return 0
    runpy.run_path(p, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(_chain_26(main()))