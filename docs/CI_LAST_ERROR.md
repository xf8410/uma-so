# CI 最近一次失败日志

- run: 47580173463
- sha: 9f61fee2bca882509535417bd3fd0b99c6f3287f

## 大小
```
```
## cargo error
```
493:error[E0133]: call to unsafe function `ura_log` is unsafe and requires unsafe function or block
494-     --> src/lib.rs:24481:5
495-      |
496-24481 | /     ura_log(
497-24482 | |         2,
498-24483 | |         &format!("action_mission_receive: sent={} fail={} total={}", sent, fail, ids.len()),
499-24484 | |     );
500-      | |_____^ call to unsafe function
501-      |
502-      = note: consult the function's documentation for information on how to avoid undefined behavior
503-
--
532:error: could not compile `hachimi_ura` (lib) due to 1 previous error; 29 warnings emitted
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

For more information about this error, try `rustc --explain E0133`.
warning: `hachimi_ura` (lib) generated 29 warnings
warning: hachimi_ura@3.30.0: SO embedded AI: umaai-matsuri=753b9d6ed5b8be133f4aaf5dbcd704f4e4610ad9 umaai-next=b2a97bcfd9b3a7ea715aa2b9504875f88e1542db
error: could not compile `hachimi_ura` (lib) due to 1 previous error; 29 warnings emitted
```
## patch 尾部
```
  partner_dist #: 1
  mt_fix_person_dist(frame): 2
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
  init-ok blocks: 1
patched src/lib.rs: 1241299 -> 1241890 bytes
  bridge pub fn config_digest: 1
  bridge MATSURI_CFG_OVERRIDE: 3
  bridge distilled_overlay: 2
  lib MT_CFG_DIGEST: 3
  lib cfg_changed: 2
ci_patch24: all anchors ok
ci_patch25: embedded-only AI; file-based manual weights disabled
ci_patch27: OK  lib.rs 1240117 -> 1240097 字符（PENDING_REQ_BODY -> 有界 FIFO）
ci_patch28: OK  lib.rs 1240097 -> 1241532 字符（安装预算 24 + 页权限自检）
ci_patch29: OK  lib.rs 1241532 -> 1244075 字符（4 worker + 队列 32 + 503 背压）
ci_patch30: OK  lib.rs 1244075 -> 1244284 字符（事件 hook 改为原函数优先）
ci_patch31: OK  lib.rs 1244284 -> 1244502 字符（makemd5 / failure_rate 原函数优先）
ci_patch32: OK  lib.rs 1244502 -> 1244692 字符（compress/exec_training 原函数优先）
ci_patch33: OK  lib.rs 1244692 -> 1244601 字符（training hook 原函数优先）
ci_patch34: OK
ci_patch35: OK  lib.rs 1245522 -> 1246433 字符（/health 加 refactor 观测块）
ci_patch36: OK  lib.rs 1246433 -> 1246851 字符，auth_capture.rs 14441 -> 14479 字符
ci_turn_journal: 应用完成
```
## verify 尾部
```
```
