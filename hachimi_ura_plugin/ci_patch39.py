#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path


SRC = Path(__file__).resolve().parent / "src"
BEGIN = "/* ci_patch39:begin */"
END = "/* ci_patch39:end */"

COUNTERS = (
    "worker_start_count",
    "worker_loop_count",
    "recompute_enter_count",
    "recompute_gate_return_count",
    "init_attempt_count",
    "init_success_count",
    "init_failure_count",
)

DIAG_FORMAT = ',"diag":{}'
STATUS_TAIL = '"data_init":"{}"}}'


def unique(text, pattern, label):
    hits = list(re.finditer(pattern, text, re.MULTILINE))
    if len(hits) != 1:
        raise ValueError(f"{label}: expected 1 match, actual {len(hits)}")
    return hits[0]


def marked(code):
    return BEGIN + code + END


def change(text, pattern, label, render):
    match = unique(text, pattern, label)
    return text[:match.start()] + render(match) + text[match.end():]


def unmark(text, label):
    pattern = re.escape(BEGIN) + r"(?:(?!" + re.escape(BEGIN) + r").)*?" + re.escape(END)
    clean = re.sub(pattern, "", text, flags=re.DOTALL)
    if BEGIN in clean or END in clean:
        raise ValueError(f"{label}: incomplete patch marker")
    return clean


def rust_module():
    fields = [f'"{name}":{{}}' for name in COUNTERS]
    fields += ['"last_uma":{}', '"last_cards_len":{}',
               '"last_gate_reason":"{}"', '"last_recompute_exit":"{}"']
    fmt = 'r#"{{' + ",".join(fields) + '}}"#'
    statics = "\n".join(
        f"    pub(super) static {name.upper()}: AtomicU64 = AtomicU64::new(0);"
        for name in COUNTERS
    )
    loads = "\n".join(f"            {name.upper()}.load(Relaxed)," for name in COUNTERS)
    return '''mod mt_diag39 {
    use std::sync::Mutex;
    use std::sync::atomic::{AtomicI32, AtomicU64, Ordering::Relaxed};

@STATICS@
    static LAST_UMA: AtomicI32 = AtomicI32::new(-1);
    static LAST_CARDS_LEN: AtomicI32 = AtomicI32::new(-1);
    static LAST_GATE_REASON: Mutex<String> = Mutex::new(String::new());
    static LAST_RECOMPUTE_EXIT: Mutex<String> = Mutex::new(String::new());

    pub(super) fn bump(counter: &AtomicU64) {
        counter.fetch_add(1, Relaxed);
    }

    fn put(slot: &Mutex<String>, value: &'static str) {
        let mut s = slot.lock().unwrap_or_else(|e| e.into_inner());
        s.clear();
        s.push_str(value);
    }

    fn get(slot: &Mutex<String>) -> String {
        slot.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    pub(super) fn gate(uma: i32, len: usize, zero: bool) {
        LAST_UMA.store(uma, Relaxed);
        LAST_CARDS_LEN.store(len.min(i32::MAX as usize) as i32, Relaxed);
        put(&LAST_GATE_REASON, match (zero, len != 6) {
            (true, true) => "both",
            (true, false) => "uma_zero",
            (false, _) => "cards_len_not_6",
        });
        put(&LAST_RECOMPUTE_EXIT, "identity_not_ready");
        bump(&RECOMPUTE_GATE_RETURN_COUNT);
    }

    pub(super) fn init_result(ok: bool) {
        if ok {
            bump(&INIT_SUCCESS_COUNT);
            put(&LAST_RECOMPUTE_EXIT, "init_ok");
        } else {
            bump(&INIT_FAILURE_COUNT);
            put(&LAST_RECOMPUTE_EXIT, "init_err");
        }
    }

    pub(super) fn snapshot() -> String {
        format!(
            @FORMAT@,
@LOADS@
            LAST_UMA.load(Relaxed),
            LAST_CARDS_LEN.load(Relaxed),
            get(&LAST_GATE_REASON),
            get(&LAST_RECOMPUTE_EXIT),
        )
    }
}

pub fn mt_diag_json() -> String {
    mt_diag39::snapshot()
}

'''.replace("@STATICS@", statics).replace("@LOADS@", loads).replace("@FORMAT@", fmt)


def bump(name):
    return f"mt_diag39::bump(&mt_diag39::{name.upper()});"


def function_edit(text, name, editor):
    sig = (
        r"^(?P<i>[ \t]*)(?:pub(?:\([^)\n]+\))?[ \t]+)?(?:unsafe[ \t]+)?fn[ \t]+"
        + name + r"\s*\([^{};]*\)[^{};]*\{"
    )
    start = unique(text, sig, name)
    # Restrict the edit to the conventional Rust item closing brace at this indent.
    end = re.search(r"^" + re.escape(start["i"]) + r"\}[ \t]*\r?$",
                    text[start.end():], re.MULTILINE)
    if not end:
        raise ValueError(f"{name}: closing brace: expected 1 match, actual 0")
    stop = start.end() + end.start()
    body = text[start.end():stop]
    return text[:start.end()] + editor(body) + text[stop:]


def worker(body):
    spawn = unique(body, r"\bspawn\s*\(\s*(?:move\s+)?\|\s*\|\s*(?P<s>\{|loop\s*\{)",
                   "worker spawn closure")
    peek = unique(body, r"\blet\s*\(\s*cur_turn\s*,\s*cur_epoch\s*\)\s*=\s*unsafe\s*\{"
                        r"\s*mt_peek_turn_protected\s*\(\s*\)\s*\}\s*;", "worker peek")
    loop = unique(body[spawn.start():peek.start()], r"\bloop\s*\{", "worker loop before peek")
    loop_pos = spawn.start() + loop.end()
    tick = bump("worker_loop_count")
    start = bump("worker_start_count")
    if spawn["s"].startswith("loop"):
        # A direct `|| loop { ... }` has no pre-loop statement position.
        tick = (
            "std::thread_local! { static MT_DIAG39_STARTED: std::cell::Cell<bool> = "
            "std::cell::Cell::new(false); }\n"
            "        MT_DIAG39_STARTED.with(|seen| { if !seen.replace(true) { "
            + start + " } });\n        " + tick
        )
    body = body[:loop_pos] + marked("\n        " + tick + "\n") + body[loop_pos:]
    if spawn["s"] == "{":
        body = body[:spawn.end()] + marked("\n        " + start + "\n") + body[spawn.end():]
    return marked("\n    matsuri_bridge::mt_set_diag_provider(mt_diag_json);\n") + body


def recompute(body):
    gate = (
        r"\bif\s+identity\.uma\s*==\s*0\s*\|\|\s*identity\.cards\.len\(\)\s*!=\s*6\s*\{"
        r"\s*MT_STATE\.store\(\s*2\s*,\s*Release\s*\)\s*;"
        r"\s*mt_set_err\(\s*format!\(\s*\"identity_not_ready\(uma=\{\}, cards=\{:\?\}\)\""
        r"\s*,\s*identity\.uma\s*,\s*identity\.cards\s*,?\s*\)\s*\)\s*;\s*(?=return\s*;)"
    )
    body = change(body, gate, "identity gate return", lambda m: m[0] + marked(
        "mt_diag39::gate(identity.uma as i32, identity.cards.len(), identity.uma == 0);\n        "
    ))
    init = (r"(?P<head>\bif\s+need_init\s*\{\s*match\s+)"
            r"(?P<call>matsuri_bridge::init\(\s*identity\.uma\s*,\s*&identity\.cards"
            r"\s*,\s*61444\s*,?\s*\))(?=\s*\{)")
    body = change(body, init, "need_init match", lambda m: m["head"] + marked(
        "{\n            " + bump("init_attempt_count") + "\n            let result = "
    ) + m["call"] + marked(
        ";\n            mt_diag39::init_result(result.is_ok());\n            result\n        }"
    ))
    return marked("\n    " + bump("recompute_enter_count") + "\n") + body


def patch_lib(text):
    text = function_edit(text, "mt_start_worker", worker)
    text = function_edit(text, "mt_recompute", recompute)
    unique(text, r"^[ \t]*(?:pub(?:\([^)\n]+\))?\s+)?fn\s+mt_set_err\s*\(", "mt_set_err")
    # Append at module scope so existing attributes stay attached to their items.
    return text + marked("\n\n" + rust_module()) + ""


def patch_bridge(text):
    defaults = dict.fromkeys(COUNTERS, 0)
    defaults.update(last_uma=-1, last_cards_len=-1, last_gate_reason="", last_recompute_exit="")
    fallback = json.dumps(defaults, separators=(",", ":"))
    helper = '''
static MT_DIAG39_PROVIDER: std::sync::Mutex<Option<fn() -> String>> =
    std::sync::Mutex::new(None);

pub fn mt_set_diag_provider(provider: fn() -> String) {
    *MT_DIAG39_PROVIDER.lock().unwrap_or_else(|e| e.into_inner()) = Some(provider);
}

fn mt_diag39_status_json() -> String {
    let provider = *MT_DIAG39_PROVIDER.lock().unwrap_or_else(|e| e.into_inner());
    match provider {
        Some(f) => f(),
        None => r#"@DEFAULT@"#.to_owned(),
    }
}
'''.replace("@DEFAULT@", fallback)
    pattern = (
        r'(?P<head>\bNone\s*=>\s*format!\(\s*r#"\{\{"ok":false,"ready":false,'
        r'"enabled":\{\},"observe_only":\{\},"data_root":"\{\}",)'
        + re.escape(STATUS_TAIL)
        + r'(?P<args>"#\s*,\s*is_enabled\(\)\s*,\s*is_observe_only\(\)\s*,'
          r'\s*json_escape\(DATA_ROOT\)\s*,\s*json_escape\(&data_init\))(?=\s*,?\s*\))'
    )
    text = change(text, pattern, "bridge ready:false format", lambda m:
                  m["head"] + STATUS_TAIL[:-2] + DIAG_FORMAT + "}}" + m["args"]
                  + marked(", mt_diag39_status_json()"))
    return text + marked("\n" + helper)


def prepare(path, patch, bridge=False):
    original = path.read_bytes()
    text = original.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    installed = BEGIN in text or END in text
    clean = unmark(text, path.name)
    if installed and bridge:
        clean = change(clean, re.escape(STATUS_TAIL[:-2] + DIAG_FORMAT + "}}"),
                       "installed bridge diag format", lambda _: STATUS_TAIL)
    result = patch(clean)
    if installed and result != text:
        raise ValueError(f"{path.name}: partial or modified ci_patch39 installation")
    return original, result.replace("\n", newline).encode("utf-8")


def main():
    try:
        entries = []
        for name, patch, bridge in (("lib.rs", patch_lib, False),
                                    ("matsuri_bridge.rs", patch_bridge, True)):
            path = SRC / name
            old, new = prepare(path, patch, bridge)
            if old != new:
                entries.append((path, old, new))
        written = []
        try:
            for path, old, new in entries:
                if path.read_bytes() != old:
                    raise ValueError(f"{path.name}: changed during patch")
                written.append((path, old))
                path.write_bytes(new)
        except Exception:
            for path, old in reversed(written):
                path.write_bytes(old)
            raise
        print("ci_patch39: patched" if entries else "ci_patch39: already applied")
        return 0
    except Exception as exc:
        print(f"::error::ci_patch39: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())