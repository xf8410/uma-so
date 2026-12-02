#!/usr/bin/env python3
"""Finalize patch24's overlay loader and expose the effective source in status."""
import sys

PATH_BRIDGE = "src/matsuri_bridge.rs"
ANCHOR_FN = "pub fn config_digest() -> u64 {"
FN_NEW = '''static CFG_SOURCE: std::sync::atomic::AtomicU8 = std::sync::atomic::AtomicU8::new(0);
static MT_LOADED_DIGEST: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

pub fn cfg_source() -> &'static str {
    if CFG_SOURCE.load(std::sync::atomic::Ordering::Relaxed) == 1 { "overlay" } else { "embedded" }
}

pub fn config_digest() -> u64 {'''

STORE_OLD = '''    let mut mat_cfg = MatsuriConfig::parse(MATSURI_CFG, cfg_overlay.as_deref())
        .map_err(|e| format!("MatsuriConfig::parse: {e}"))?;'''

STORE_NEW = '''    let (mut mat_cfg, used_overlay) = match MatsuriConfig::parse(MATSURI_CFG, cfg_overlay.as_deref()) {
        Ok(cfg) => (cfg, cfg_overlay.is_some()),
        Err(e) if cfg_overlay.is_some() => {
            unsafe { crate::ura_log(2, &format!("MatsuriConfig: invalid overlay {}: {e:#}; retrying embedded", MATSURI_CFG_OVERRIDE)); }
            let cfg = MatsuriConfig::parse(MATSURI_CFG, None).map_err(|base|
                format!("MatsuriConfig: overlay: {e:#}; embedded fallback: {base:#}"))?;
            (cfg, false)
        }
        Err(e) => return Err(format!("MatsuriConfig: embedded: {e:#}")),
    };
    CFG_SOURCE.store(u8::from(used_overlay), std::sync::atomic::Ordering::Relaxed);
    // Fingerprint of inputs evaluated, including a rejected overlay, not proof it was used.
    MT_LOADED_DIGEST.store(config_digest(), std::sync::atomic::Ordering::Relaxed);'''

FMT_OLD = '''"advice_search":{},"event_search":{},"distilled":{},"last_elapsed_ms":{}'''
FMT_NEW = '''"advice_search":{},"event_search":{},"distilled":{},"cfg_source":"{}","cfg_digest":{},"cfg_file_digest":{},"last_elapsed_ms":{}'''
ARG_OLD = '''                b.distilled_loaded,
                b.last_elapsed_ms,'''
ARG_NEW = '''                b.distilled_loaded,
                cfg_source(),
                MT_LOADED_DIGEST.load(std::sync::atomic::Ordering::Relaxed),
                config_digest(),
                b.last_elapsed_ms,'''


def main() -> int:
    with open(PATH_BRIDGE, encoding="utf-8") as src:
        s = src.read()
    for label, old, new in (("digest", ANCHOR_FN, FN_NEW), ("parse", STORE_OLD, STORE_NEW),
                            ("status", FMT_OLD, FMT_NEW), ("args", ARG_OLD, ARG_NEW)):
        if s.count(old) != 1:
            print(f"::error::ci_patch25: {label} anchor count={s.count(old)}")
            return 1
        s = s.replace(old, new, 1)
    with open(PATH_BRIDGE, "w", encoding="utf-8") as dst:
        dst.write(s)
    print("ci_patch25: all anchors ok; overlay fallback enabled")
    return 0


def _chain_26(rc: int) -> int:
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