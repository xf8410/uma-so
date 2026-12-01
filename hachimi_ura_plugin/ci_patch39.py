#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
BEGIN = "// ci_patch39:begin"
END = "// ci_patch39:end"
ID = r"[A-Za-z_][A-Za-z_0-9]*"


def warning(message):
    print("::warning::ci_patch39: " + escape(message), flush=True)


def escape(message):
    return str(message).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def choose(label, candidates, required=True):
    for name, hits in candidates:
        hits = list(hits)
        warning(f"{label} [{name}] matches={len(hits)}")
        if len(hits) == 1:
            return hits[0]
    if required:
        raise ValueError(f"{label}: no unambiguous anchor; source left unchanged")
    return None


def mask(source):
    # Preserve offsets and newlines while excluding Rust comments and literals.
    out = list(source)
    token = re.compile(
        r'//[^\n]*|/\*|(?:br|cr|r)(#{0,255})"|'
        r'''(?:b|c)?"(?:\\[\s\S]|[^"\\])*"|'''
        r"""(?:b)?'(?:\\(?:u\{[0-9a-fA-F_]+\}|x[0-9a-fA-F]{2}|.)|[^'\\\n])'"""
    )
    i = 0
    while True:
        m = token.search(source, i)
        if not m:
            return "".join(out)
        end = m.end()
        if m.group() == "/*":
            depth = 1
            for t in re.finditer(r"/\*|\*/", source[end:]):
                depth += 1 if t.group() == "/*" else -1
                if depth == 0:
                    end += t.end()
                    break
            else:
                raise ValueError("unterminated Rust block comment")
        elif m.group(1) is not None:
            terminator = '"' + m.group(1)
            j = source.find(terminator, end)
            if j < 0:
                raise ValueError("unterminated raw Rust string")
            end = j + len(terminator)
        for j in range(m.start(), end):
            if out[j] not in "\r\n":
                out[j] = " "
        i = end


def close(code, start):
    stack = []
    pairs = {"(": ")", "[": "]", "{": "}"}
    for i in range(start, len(code)):
        c = code[i]
        if c in pairs:
            stack.append(pairs[c])
        elif c in ")]}":
            if not stack or stack.pop() != c:
                raise ValueError(f"unbalanced Rust delimiter at offset {i}")
            if not stack:
                return i
    raise ValueError(f"unterminated delimiter at offset {start}")


def function(code, name, exact):
    head = choose(name, [
        ("shown signature", re.finditer(re.escape(exact), code)),
        ("function token", re.finditer(r"\bfn\s+" + name + r"\s*\(", code)),
    ])
    start = code.index("{", head.end())
    return start, close(code, start)


def anchor(code, label, exact, fallback):
    return choose(label, [
        ("shown text", re.finditer(re.escape(exact), code)),
        ("tokens", re.finditer(fallback, code)),
    ])


def edit(text, changes):
    limit = len(text)
    for a, b, value in sorted(changes, reverse=True):
        if not 0 <= a <= b <= limit:
            raise ValueError("overlapping patch sites")
        text = text[:a] + value + text[b:]
        limit = a
    return text


DIAG = r'''
// ci_patch39:begin
mod ci_patch39_diag {
    use std::sync::atomic::{AtomicI64, AtomicU64, Ordering::Relaxed};

    pub(super) static STARTED: AtomicU64 = AtomicU64::new(0);
    pub(super) static LOOPS: AtomicU64 = AtomicU64::new(0);
    pub(super) static IDLE: AtomicU64 = AtomicU64::new(0);
    pub(super) static ENTER: AtomicU64 = AtomicU64::new(0);
    pub(super) static GATE: AtomicU64 = AtomicU64::new(0);
    pub(super) static UMA: AtomicI64 = AtomicI64::new(-1);
    pub(super) static CARDS: AtomicI64 = AtomicI64::new(-1);
    pub(super) static ATTEMPT: AtomicU64 = AtomicU64::new(0);
    pub(super) static OK: AtomicU64 = AtomicU64::new(0);
    pub(super) static ERR: AtomicU64 = AtomicU64::new(0);
    pub(super) static EXIT: AtomicU64 = AtomicU64::new(0);

    pub(super) fn count(v: &AtomicU64) { v.fetch_add(1, Relaxed); }
    pub(super) fn init_result<T, E>(r: Result<T, E>) -> Result<T, E> {
        count(if r.is_ok() { &OK } else { &ERR });
        r
    }
    pub(super) fn fields() -> String {
        let hit = super::MT_LAST_HIT.load(Relaxed);
        let age: i128 = if hit == 0 { -1 } else {
            super::wb_now_ms().saturating_sub(hit) as i128
        };
        let gate = GATE.load(Relaxed);
        let reason = if gate == 0 { "not_seen" } else { __GATE_REASON__ };
        let exit = match EXIT.load(Relaxed) {
            0 => "not_seen",
            __EXIT_CASES__
            _ => "unknown",
        };
        format!(concat!(
            ",\"worker_started\":{},\"worker_loops\":{},\"last_hit_age_ms\":{},",
            "\"idle_now\":{},\"recompute_enter\":{},\"identity_gate_return\":{},",
            "\"last_uma\":{},\"last_cards_len\":{},\"last_gate_reason\":\"{}\",",
            "\"init_attempt\":{},\"init_ok\":{},\"init_err\":{},\"last_exit\":\"{}\""
        ), STARTED.load(Relaxed), LOOPS.load(Relaxed), age, IDLE.load(Relaxed),
           ENTER.load(Relaxed), gate, UMA.load(Relaxed), CARDS.load(Relaxed),
           reason, ATTEMPT.load(Relaxed), OK.load(Relaxed), ERR.load(Relaxed), exit)
    }
}
// ci_patch39:end
'''


def gate_parts(code):
    # Accept only a plain identity predicate with one direct return. Never
    # evaluate the predicate again, or guess fields absent from the source.
    found = []
    for m in re.finditer(r"\bif\s+([^{};]+?)\s*\{", code):
        cond = m.group(1)
        body_end = close(code, m.end() - 1)
        body = code[m.end():body_end]
        returns = list(re.finditer(r"\breturn\s*;", body))
        if len(returns) != 1 or "{" in body[:returns[0].start()]:
            continue
        names = r"(?:(?:" + ID + r")\s*\.\s*)*"
        uma = set(re.findall(r"\b(" + names + r"(?:uma|uma_id|chara_id))\b", cond))
        cards = set(re.findall(
            r"\b(" + names + r"(?:cards_len|card_count|cards_count|"
            r"(?:cards|support_cards|card_ids|support_card_ids)\s*\.\s*len\s*\(\s*\)))", cond
        ))
        empty = re.findall(
            r"\b(" + names + r"(?:cards|support_cards|card_ids|support_card_ids))"
            r"\s*\.\s*is_empty\s*\(\s*\)", cond
        )
        cards.update(x + ".len()" for x in empty)
        if len(uma) == len(cards) == 1:
            found.append((m, m.end() + returns[0].start(), uma.pop(), cards.pop()))
    return choose("identity gate", [
        ("uma and cards predicate", found),
        ("unique identity-related gate", [x for x in found if "identity" in x[0].group()]),
    ])


def init_sites(code):
    calls = []
    for m in re.finditer(r"\b(?:crate\s*::\s*)?matsuri_bridge\s*::\s*(" + ID + r")\s*\(", code):
        if "init" in m.group(1).lower():
            calls.append((m.start(), close(code, m.end() - 1) + 1, m.group(1)))
    return choose("bridge initialization in mt_recompute", [
        ("init call", calls),
        ("bridge init function name", [c for c in calls if c[2] in
         {"init", "try_init", "ensure_init", "initialize", "ensure_initialized"}]),
    ])


def patch_lib(text):
    code = mask(text)
    a, b = function(code, "mt_start_worker", "fn mt_start_worker() {".rstrip(" {"))
    worker = code[a:b]
    spawn = anchor(worker, "worker closure", ".spawn(|| {", r"\.\s*spawn\s*\(\s*(?:move\s+)?\|\s*\|\s*\{")
    loops = anchor(worker[spawn.end():], "worker loop", "loop {", r"\bloop\s*\{")
    idle = anchor(worker, "idle branch", "if idle {", r"\bif\s+idle\s*\{")
    d = "crate::ci_patch39_diag::"
    order = "std::sync::atomic::Ordering::Relaxed"
    changes = []

    def insert(pos, value):
        changes.append((pos, pos, value))

    def store(name, value):
        return f"{d}{name}.store({value}, {order});"

    def count(name):
        return f"{d}count(&{d}{name});"

    insert(a + spawn.end(), "\n                " + store("STARTED", "1"))
    insert(a + spawn.end() + loops.end(), "\n                    " + count("LOOPS"))
    insert(a + idle.start(), store("IDLE", "idle as u64") + "\n                    ")

    a, b = function(code, "mt_recompute",
                    "unsafe fn mt_recompute(peek_turn: i32, peek_epoch: i32, peek_hash: u64)")
    rec = code[a + 1:b]
    base = a + 1
    insert(base, "\n    " + count("ENTER"))
    gate, gate_return, uma, cards = gate_parts(rec)
    insert(base + gate.start(), store("UMA", f"({uma}) as i64") + "\n    "
           + store("CARDS", f"({cards}) as i64") + "\n    ")

    ia, ib, _ = init_sites(rec)
    insert(base + ia, "{ " + count("ATTEMPT") + " " + d + "init_result(")
    insert(base + ib, ") }")

    cases = ['1 => "completed",']
    for n, m in enumerate(re.finditer(r"\breturn\s*;", rec), 2):
        pos = m.start()
        line = text.count("\n", 0, base + pos) + 1
        start = rec.rfind("{", 0, pos)
        prefix = rec[max(0, start - 160):pos]
        label = f"return_lib_rs_{line}"
        extra = ""
        if pos == gate_return:
            label = "identity_gate_return"
            extra = count("GATE") + " "
        elif "SIGSEGV_COOLDOWN_UNTIL" in prefix:
            label = "sigsegv_cooldown"
        elif 'sigsegv_recovered_in_worker' in text[base + max(0, pos - 650):base + pos] and "MT_ATTEMPTED_AT" in prefix:
            label = "sigsegv_recovered_in_worker"
        cases.append(f'{n} => "{label}",')
        # A block expression also remains valid as an unbraced match arm.
        changes.append((base + pos, base + m.end(),
                        "{ " + extra + store("EXIT", str(n)) + " return; };"))
    # Preserve a possible unit-valued tail expression.
    insert(base, "\n    {")
    insert(b, "\n    };\n    " + store("EXIT", "1") + "\n")

    # Only identifier/operator predicates are used as JSON string contents.
    reason = " ".join(rec[gate.start(1):gate.end(1)].split())
    if not re.fullmatch(r"[A-Za-z0-9_ .():<>=!&|+\-*/%]+", reason):
        reason = "identity_gate_return"
    diag = DIAG.replace("__GATE_REASON__", json.dumps(reason)).replace(
        "__EXIT_CASES__", "\n            ".join(cases))
    return edit(text, changes).rstrip("\r\n") + "\n" + diag


def patch_bridge(text):
    code = mask(text)
    a, b = function(code, "status_json", "pub fn status_json() -> String")
    status = code[a:b]
    match = anchor(status, "status dispatch", "match guard.as_ref() {",
                   r"\bmatch\s+guard\s*\.\s*as_ref\s*\(\s*\)\s*\{")
    start = a + match.end()
    arms = code[start:close(code, start - 1)]
    arm = anchor(arms, "not-ready status arm", "None => format!(",
                 r"\bNone\s*=>\s*format\s*!\s*\(")
    p = start + arm.end() - 1
    q = close(code, p) + 1
    fmt = text[p:q]
    if not re.search(r'"ready"\s*:\s*false', fmt):
        raise ValueError("status None arm is not the shown ready:false JSON object")
    return edit(text, [
        (p - len(re.search(r"format\s*!\s*$", code[:p]).group()), p,
         "{ /* ci_patch39:begin */\n            let mut json = format!"),
        (q, q, ';\n            json.pop();\n'
         '            json.push_str(&crate::ci_patch39_diag::fields());\n'
         "            json.push('}');\n            json\n        } /* ci_patch39:end */"),
    ])


def main():
    try:
        paths = [SRC / "lib.rs", SRC / "matsuri_bridge.rs"]
        original = [p.read_bytes() for p in paths]
        texts = [s.decode("utf-8") for s in original]
        marks = [(s.count("ci_patch39:begin"), s.count("ci_patch39:end")) for s in texts]
        if marks == [(1, 1), (1, 1)]:
            return 0
        if any(x != (0, 0) for x in marks):
            raise ValueError(f"incomplete patch markers: {marks}")
        updated = []
        for text, patch in zip(texts, (patch_lib, patch_bridge)):
            crlf = "\r\n" in text and "\n" not in text.replace("\r\n", "")
            result = patch(text.replace("\r\n", "\n") if crlf else text)
            updated.append((result.replace("\n", "\r\n") if crlf else result).encode("utf-8"))
        if any(p.read_bytes() != s for p, s in zip(paths, original)):
            raise ValueError("source changed during patch planning")
        touched = []
        try:
            for i, p in enumerate(paths):
                touched.append(i)
                p.write_bytes(updated[i])
        except OSError:
            for i in reversed(touched):
                paths[i].write_bytes(original[i])
            raise
        return 0
    except Exception as exc:
        print("::error::ci_patch39: " + escape(exc), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())