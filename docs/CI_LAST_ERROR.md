# CI 最近一次失败日志

- run: 47579795604
- sha: 366332a32314d255cef157be047f019e9c3bb54d

## 大小
```
```
## cargo error
```
309:error[E0308]: mismatched types
310-     --> src/lib.rs:24369:26
311-      |
312-24369 |             if safe_read((id_array as usize + 0x18) as usize, &mut len_buf) {
313-      |                --------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `u64`, found `usize`
314-      |                |
315-      |                arguments to this function are incorrect
316-      |
317-note: function defined here
318-     --> src/lib.rs:14083:4
319-      |
--
327:error[E0308]: mismatched types
328-     --> src/lib.rs:24369:16
329-      |
330-24369 |             if safe_read((id_array as usize + 0x18) as usize, &mut len_buf) {
331-      |                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `bool`, found `isize`
332-
333:error[E0308]: mismatched types
334-     --> src/lib.rs:24375:34
335-      |
336-24375 |                     if safe_read(id_array as usize + 0x20 + i * 4, &mut b) {
337-      |                        --------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `u64`, found `usize`
338-      |                        |
339-      |                        arguments to this function are incorrect
340-      |
341-note: function defined here
342-     --> src/lib.rs:14083:4
343-      |
--
351:error[E0308]: mismatched types
352-     --> src/lib.rs:24375:24
353-      |
354-24375 |                     if safe_read(id_array as usize + 0x20 + i * 4, &mut b) {
355-      |                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `bool`, found `isize`
356-
357-warning: unnecessary `unsafe` block
358-   --> src/hook_registry.rs:105:18
359-    |
360-105 |         let ok = unsafe { be.install(target as *mut c_void, repl, &mut orig as *mut _) };
361-    |                  ^^^^^^ unnecessary `unsafe` block
--
541:error[E0133]: call to unsafe function `ura_log` is unsafe and requires unsafe function or block
542-     --> src/lib.rs:24481:5
543-      |
544-24481 | /     ura_log(
545-24482 | |         2,
546-24483 | |         &format!("action_mission_receive: sent={} fail={} total={}", sent, fail, ids.len()),
547-24484 | |     );
548-      | |_____^ call to unsafe function
549-      |
550-      = note: consult the function's documentation for information on how to avoid undefined behavior
551-
--
581:error: could not compile `hachimi_ura` (lib) due to 5 previous errors; 29 warnings emitted
```
## cargo 尾部
```
warning: value assigned to `all_events_count` is never read
     --> src/lib.rs:27987:37
      |
27987 |       let mut all_events_count: i32 = 0;
      |                                       ^ this value is reassigned later and never used
...
28026 | /             all_events_count = conn
28027 | |                 .query_row("SELECT COUNT(*) FROM single_mode_story_data", [], |r| {
28028 | |                     r.get(0)
28029 | |                 })
28030 | |                 .unwrap_or(0);
      | |_____________________________- `all_events_count` is overwritten here before the previous value is read

warning: unused variable: `ds_class`
     --> src/lib.rs:28516:9
      |
28516 |     let ds_class = get_class_from_object(ds_obj);
      |         ^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_ds_class`

warning: unused variable: `is_literal`
     --> src/lib.rs:29540:13
      |
29540 |         let is_literal = match field_get_flags {
      |             ^^^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_is_literal`

Some errors have detailed explanations: E0133, E0308.
For more information about an error, try `rustc --explain E0133`.
warning: `hachimi_ura` (lib) generated 29 warnings
warning: hachimi_ura@3.30.0: SO embedded AI: umaai-matsuri=753b9d6ed5b8be133f4aaf5dbcd704f4e4610ad9 umaai-next=b2a97bcfd9b3a7ea715aa2b9504875f88e1542db
error: could not compile `hachimi_ura` (lib) due to 5 previous errors; 29 warnings emitted
```
## patch 尾部
```
  partner_dist #: 1
  mt_fix_person_dist(frame): 2
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
  init-ok blocks: 1
patched src/lib.rs: 1241284 -> 1241875 bytes
  bridge pub fn config_digest: 1
  bridge MATSURI_CFG_OVERRIDE: 3
  bridge distilled_overlay: 2
  lib MT_CFG_DIGEST: 3
  lib cfg_changed: 2
ci_patch24: all anchors ok
ci_patch25: embedded-only AI; file-based manual weights disabled
ci_patch27: OK  lib.rs 1240102 -> 1240082 字符（PENDING_REQ_BODY -> 有界 FIFO）
ci_patch28: OK  lib.rs 1240082 -> 1241517 字符（安装预算 24 + 页权限自检）
ci_patch29: OK  lib.rs 1241517 -> 1244060 字符（4 worker + 队列 32 + 503 背压）
ci_patch30: OK  lib.rs 1244060 -> 1244269 字符（事件 hook 改为原函数优先）
ci_patch31: OK  lib.rs 1244269 -> 1244487 字符（makemd5 / failure_rate 原函数优先）
ci_patch32: OK  lib.rs 1244487 -> 1244677 字符（compress/exec_training 原函数优先）
ci_patch33: OK  lib.rs 1244677 -> 1244586 字符（training hook 原函数优先）
ci_patch34: OK
ci_patch35: OK  lib.rs 1245507 -> 1246418 字符（/health 加 refactor 观测块）
ci_patch36: OK  lib.rs 1246418 -> 1246836 字符，auth_capture.rs 14441 -> 14479 字符
ci_turn_journal: 应用完成
```
## verify 尾部
```
```
