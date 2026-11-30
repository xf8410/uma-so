#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ci_patch36 —— 观测记录去掉「写入时 hex」与「持锁序列化」（第 11 步）

两个热点都在 UnityWebRequest 的请求路径上，每个请求都跑一次：

1. 写入端：
       let body_hex = body_bytes.iter().map(|b| format!("{:02x}", b)).collect::<String>();
   每字节一次 format! 分配。一个 30KB 的请求体就是 3 万次小分配。
   而且 hex 是 2 倍内存，256 条记录上限下最坏能吃掉几十 MB。

2. 读取端（/api/sniff/unity）：
       UNITY_OBSERVATIONS.lock().map(|g| g.iter().map(|x| format!(...)).collect())
   整个 JSON 序列化（含 256 条 × 每条 `json_escape(body_hex)` 全量扫描）都在锁内做。
   这个锁和 unity_send hook 的写入端是同一把 —— 前端一拉取，游戏线程就被卡住。

改法：记录里存 `Arc<[u8]>` 原始字节，hex 只在端点到访时生成；锁内只 clone Arc，
序列化放到锁外。**输出字节完全不变**（同样是全量 hex、同样的 JSON 字段顺序）。
"""

import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent / "src" / "lib.rs"

A_STRUCT = "struct UnityRequestObservation {"
N_STRUCT = "#[derive(Clone)]\nstruct UnityRequestObservation {"

A_FIELD = "    body_size: usize,\n    body_hex: String,"
N_FIELD = "    body_size: usize,\n    /// \u539f\u59cb\u5b57\u8282\uff1ahex \u6539\u5230\u7aef\u70b9\u8bf7\u6c42\u65f6\u624d\u751f\u6210\uff0c\u5199\u5165\u7aef\u4e0d\u518d\u9010\u5b57\u8282\u5206\u914d\n    body: std::sync::Arc<[u8]>,"

A_WRITE = """    let (body_size, body_hex, content_type) = if upload.is_null() {\n        (0, String::new(), String::new())\n    } else {\n        let upload_class = get_class_from_object(upload);\n        let data = if upload_class.is_null() {\n            ptr::null_mut()\n        } else {\n            call_getter_on_instance(upload_class, upload, "get_data")\n        };\n        let body_bytes = read_il2cpp_byte_array(data);\n        let body_hex = body_bytes.iter().map(|b| format!("{:02x}", b)).collect::<String>();\n        (\n            body_bytes.len(),\n            body_hex,\n            unity_get_string(upload, "get_contentType"),\n        )\n    };"""

N_WRITE = """    // \u2605 ci_patch36: \u5199\u5165\u7aef\u53ea\u5b58\u539f\u59cb\u5b57\u8282\uff0c\u4e0d\u518d\u9010\u5b57\u8282 format!\n    let (body_size, body, content_type) = if upload.is_null() {\n        (0usize, std::sync::Arc::from(&[][..]), String::new())\n    } else {\n        let upload_class = get_class_from_object(upload);\n        let data = if upload_class.is_null() {\n            ptr::null_mut()\n        } else {\n            call_getter_on_instance(upload_class, upload, "get_data")\n        };\n        let body_bytes = read_il2cpp_byte_array(data);\n        let n = body_bytes.len();\n        (\n            n,\n            std::sync::Arc::from(body_bytes.into_boxed_slice()),\n            unity_get_string(upload, "get_contentType"),\n        )\n    };"""

A_ITEM = "        body_size,\n        body_hex,\n        content_type,"
N_ITEM = "        body_size,\n        body,\n        content_type,"

A_READ = """        let entries = UNITY_OBSERVATIONS.lock().map(|g| {\n        g.iter().filter(|x| x.id > after_id).map(|x| format!(\n            r#"{{"id":{},"timestamp_ms":{},"method":"{}","path":"{}","body_size":{},"body_hex":"{}","content_type":"{}"}}"#,\n            x.id, x.timestamp_ms, json_escape(&x.method), json_escape(&x.path),\n            x.body_size, x.body_hex, json_escape(&x.content_type)\n        )).collect::<Vec<_>>()\n    }).unwrap_or_default();"""

N_READ = """        // \u2605 ci_patch36: \u9501\u5185\u53ea clone Arc\uff0c\u5e8f\u5217\u5316\u4e0e hex \u7f16\u7801\u653e\u5230\u9501\u5916\n        let snapshot: Vec<UnityRequestObservation> = UNITY_OBSERVATIONS\n            .lock()\n            .map(|g| g.iter().filter(|x| x.id > after_id).cloned().collect())\n            .unwrap_or_default();\n        let entries = snapshot\n            .iter()\n            .map(|x| format!(\n                r#"{{"id":{},"timestamp_ms":{},"method":"{}","path":"{}","body_size":{},"body_hex":"{}","content_type":"{}"}}"#,\n                x.id,\n                x.timestamp_ms,\n                json_escape(&x.method),\n                json_escape(&x.path),\n                x.body_size,\n                ffi_guard::body_to_hex(&x.body[..], x.body.len()),\n                json_escape(&x.content_type)\n            ))\n            .collect::<Vec<_>>();"""


def fail(msg):
    print("::error::ci_patch36: " + msg)
    return 1


def main():
    if not LIB.exists():
        return fail("找不到 src/lib.rs")
    s = LIB.read_text(encoding="utf-8")
    before = len(s)

    if "ci_patch36" in s:
        print("ci_patch36: 已应用，跳过")
        return 0

    steps = [("struct", A_STRUCT, N_STRUCT, 1), ("field", A_FIELD, N_FIELD, 1),
             ("write", A_WRITE, N_WRITE, 1), ("item", A_ITEM, N_ITEM, 1),
             ("read", A_READ, N_READ, 1)]
    for name, a, n, want in steps:
        if name == "field":
            start = s.index(N_STRUCT) + len(N_STRUCT)
            end = s.find("\n}", start)
            if end == -1:
                return fail("找不到 UnityRequestObservation 结构体结尾")
        else:
            start, end = 0, len(s)
        c = s.count(a, start, end)
        if c != want:
            return fail("%s 锚点命中 %d 次（应为 %d）" % (name, c, want))
        pos = s.index(a, start, end)
        s = s[:pos] + n + s[pos + len(a):]

    start = s.index(N_STRUCT) + len(N_STRUCT)
    end = s.index("\n}", start)
    fields = s[start:end]
    if "body_hex: String" in fields:
        return fail("UnityRequestObservation 残留旧字段: body_hex: String")
    if N_FIELD not in fields:
        return fail("UnityRequestObservation 缺少原始字节字段: body: std::sync::Arc<[u8]>")
    for name, block in (("write", N_WRITE), ("item", N_ITEM), ("read", N_READ)):
        if block not in s:
            return fail("缺少补丁代码块: " + name)

    LIB.write_text(s, encoding="utf-8")
    print("ci_patch36: OK  lib.rs %d -> %d 字符（观测记录改存原始字节，锁外编码）" % (before, len(s)))
    return 0


if __name__ == "__main__":
    sys.exit(main())