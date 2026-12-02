#!/usr/bin/env python3
"""Install the bundled main config; keep distilled and later patches unchanged."""
from pathlib import Path
import runpy
import sys
import ci_patch24 as prev

BRIDGE = Path('src/matsuri_bridge.rs')
LOAD = '''    let mut mat_cfg = MatsuriConfig::parse(MATSURI_CFG, None)
        .map_err(|e| format!("MatsuriConfig: embedded: {e:#}"))?;
    if let Err(e) = sync_bundled_main_config() {
        unsafe { crate::ura_log(2, &format!("MatsuriConfig: write {} failed: {e}; using embedded", MATSURI_CFG_OVERRIDE)); }
    }
    MT_LOADED_DIGEST.store(config_digest(), std::sync::atomic::Ordering::Relaxed);'''
HELPER = '''static MT_LOADED_DIGEST: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub fn cfg_source() -> &'static str { "embedded" }

// Never use the phone copy as a parser input. Replace differing bytes with no backup.
fn sync_bundled_main_config() -> std::io::Result<()> {
    use std::io::Write;
    static SEQ: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let path = std::path::Path::new(MATSURI_CFG_OVERRIDE);
    if std::fs::read(path).ok().as_deref() == Some(MATSURI_CFG.as_bytes()) { return Ok(()); }
    let dir = path.parent().expect("absolute config path");
    std::fs::create_dir_all(dir)?;
    let (tmp, mut f) = loop {
        let seq = SEQ.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let p = dir.join(format!(".matsuri_config.{}.{}.tmp", std::process::id(), seq));
        match std::fs::OpenOptions::new().write(true).create_new(true).open(&p) {
            Ok(f) => break (p, f),
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    };
    let result = (|| { f.write_all(MATSURI_CFG.as_bytes())?; f.sync_all()?; drop(f); std::fs::rename(&tmp, path) })();
    if result.is_err() { let _ = std::fs::remove_file(&tmp); }
    result
}

pub fn config_digest() -> u64 {'''


def main():
    src = BRIDGE.read_text(encoding='utf-8')
    fmt = '"distilled":{},"last_elapsed_ms":{}'
    args = '                b.distilled_loaded,\n                b.last_elapsed_ms,'
    for old, new in [(prev.PARSE_NEW, LOAD), ('pub fn config_digest() -> u64 {', HELPER),
                     (fmt, '"distilled":{},"cfg_source":"{}","cfg_digest":{},"cfg_file_digest":{},"last_elapsed_ms":{}'),
                     (args, args.replace('                b.last_elapsed_ms,', '                cfg_source(),\n                MT_LOADED_DIGEST.load(std::sync::atomic::Ordering::Relaxed),\n                config_digest(),\n                b.last_elapsed_ms,'))]:
        if src.count(old) != 1:
            sys.exit(f'ci_patch25: expected unique anchor {old[:64]!r}; got {src.count(old)}')
        src = src.replace(old, new, 1)
    BRIDGE.write_text(src, encoding='utf-8')
    print('ci_patch25: bundled main config replaces phone copy; no overlay or backup')
    runpy.run_path(str(Path(__file__).resolve().with_name('ci_patch26.py')), run_name='__main__')

if __name__ == '__main__':
    main()