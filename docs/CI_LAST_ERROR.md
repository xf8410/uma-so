# CI 最近一次失败日志

- run: 46454347806
- sha: cc7ce1ad167f5ed426fbc115776445f25e19fe85

## 大小
```
```
## cargo error
```
308:error[E0119]: conflicting implementations of trait `Clone` for type `UnityRequestObservation`
309-    --> src/lib.rs:1152:10
310-     |
311-1151 | #[derive(Clone)]
312-     |          ----- first implementation here
313-1152 | #[derive(Clone)]
314-     |          ^^^^^ conflicting implementation for `UnityRequestObservation`
315-
316:error[E0609]: no field `body_hex` on type `&UnityRequestObservation`
317-   --> src/auth_capture.rs:253:54
318-    |
319-253 |                 seen[i] = Some((o.id, o.body_size, o.body_hex.clone()));
320-    |                                                      ^^^^^^^^ unknown field
321-    |
322-    = note: available fields are: `id`, `timestamp_ms`, `method`, `path`, `body_size` ... and 2 others
323-
324-warning: unnecessary `unsafe` block
325-   --> src/hook_registry.rs:105:18
326-    |
--
423:error: could not compile `hachimi_ura` (lib) due to 2 previous errors; 15 warnings emitted
```
## cargo 尾部
```

warning: value assigned to `all_events_count` is never read
     --> src/lib.rs:27711:37
      |
27711 |       let mut all_events_count: i32 = 0;
      |                                       ^ this value is reassigned later and never used
...
27750 | /             all_events_count = conn
27751 | |                 .query_row("SELECT COUNT(*) FROM single_mode_story_data", [], |r| {
27752 | |                     r.get(0)
27753 | |                 })
27754 | |                 .unwrap_or(0);
      | |_____________________________- `all_events_count` is overwritten here before the previous value is read

warning: unused variable: `ds_class`
     --> src/lib.rs:28240:9
      |
28240 |     let ds_class = get_class_from_object(ds_obj);
      |         ^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_ds_class`

warning: unused variable: `is_literal`
     --> src/lib.rs:29264:13
      |
29264 |         let is_literal = match field_get_flags {
      |             ^^^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_is_literal`

Some errors have detailed explanations: E0119, E0609.
For more information about an error, try `rustc --explain E0119`.
warning: `hachimi_ura` (lib) generated 15 warnings
error: could not compile `hachimi_ura` (lib) due to 2 previous errors; 15 warnings emitted
```
## patch 尾部
```
  init-ok blocks: 1
patched src/lib.rs: 1223298 -> 1223889 bytes
  bridge pub fn config_digest: 1
  bridge MATSURI_CFG_OVERRIDE: 3
  bridge distilled_overlay: 2
  lib MT_CFG_DIGEST: 3
  lib cfg_changed: 2
ci_patch24: all anchors ok
patched src/matsuri_bridge.rs: 37260 -> 38147 bytes
  pub fn cfg_source: 1
  MT_LOADED_DIGEST: 3
  cfg_file_digest: 1
  cfg_source(): 2
ci_patch25: all anchors ok
ci_patch26: OK  lib.rs 1223889 -> 1224018 字符，挂载 signal_guard,ffi_guard,inflight,hook_registry,layout
ci_patch27: OK  lib.rs 1224018 -> 1223998 字符（PENDING_REQ_BODY -> 有界 FIFO）
ci_patch28: OK  lib.rs 1223998 -> 1225433 字符（安装预算 24 + 页权限自检）
ci_patch29: OK  lib.rs 1225433 -> 1227976 字符（4 worker + 队列 32 + 503 背压）
ci_patch30: OK  lib.rs 1227976 -> 1228185 字符（事件 hook 改为原函数优先）
ci_patch31: OK  lib.rs 1228185 -> 1228403 字符（makemd5 / failure_rate 原函数优先）
ci_patch32: OK  lib.rs 1228403 -> 1228593 字符（compress/exec_training 原函数优先）
ci_patch33: OK  lib.rs 1228593 -> 1228502 字符（training hook 原函数优先）
ci_patch34: OK
ci_patch35: OK  lib.rs 1228645 -> 1229556 字符（/health 加 refactor 观测块）
ci_patch36: OK  lib.rs 1229556 -> 1229991 字符（观测记录改存原始字节，锁外编码）
```
## verify 尾部
```
```
