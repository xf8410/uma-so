# CI 最近一次失败日志

- run: 47579141832
- sha: ac3a743ab70dea79b9b9be0e98d78b39d579298b

## 大小
```
```
## cargo error
```
286:error: expected one of `)`, `,`, `.`, `?`, or an operator, found `""`
287-     --> src/lib.rs:31371:30
288-      |
289-31371 |         if r.contains(""error"") {
290-      |                              -^
291-      |                              |
292-      |                              expected one of `)`, `,`, `.`, `?`, or an operator
293-      |                              help: missing `,`
294-
295-warning: unused doc comment
296-     --> src/lib.rs:12175:5
--
318:error: suffixes on string literals are invalid
319-     --> src/lib.rs:31371:23
320-      |
321-31371 |         if r.contains(""error"") {
322-      |                       ^^^^^^^ invalid suffix `error`
323-
324:error[E0308]: mismatched types
325-     --> src/lib.rs:31265:26
326-      |
327-31265 |             if safe_read((id_array as usize + 0x18) as usize, &mut len_buf) {
328-      |                --------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `u64`, found `usize`
329-      |                |
330-      |                arguments to this function are incorrect
331-      |
332-note: function defined here
333-     --> src/lib.rs:14083:4
334-      |
--
342:error[E0308]: mismatched types
343-     --> src/lib.rs:31265:16
344-      |
345-31265 |             if safe_read((id_array as usize + 0x18) as usize, &mut len_buf) {
346-      |                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `bool`, found `isize`
347-
348:error[E0308]: mismatched types
349-     --> src/lib.rs:31271:34
350-      |
351-31271 |                     if safe_read(id_array as usize + 0x20 + i * 4, &mut b) {
352-      |                        --------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `u64`, found `usize`
353-      |                        |
354-      |                        arguments to this function are incorrect
355-      |
356-note: function defined here
357-     --> src/lib.rs:14083:4
358-      |
--
366:error[E0308]: mismatched types
367-     --> src/lib.rs:31271:24
368-      |
369-31271 |                     if safe_read(id_array as usize + 0x20 + i * 4, &mut b) {
370-      |                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `bool`, found `isize`
371-
372:error[E0061]: this method takes 1 argument but 2 arguments were supplied
373-     --> src/lib.rs:31371:14
374-      |
375-31371 |         if r.contains(""error"") {
376-      |              ^^^^^^^^ ------- unexpected argument #1
377-      |
378-note: method defined here
379-     --> /rustc/8bab26f4f68e0e26f0bb7960be334d5b520ea452/library/core/src/str/mod.rs:1367:11
380-help: remove the extra argument
381-      |
382-31371 -         if r.contains(""error"") {
--
599:error: could not compile `hachimi_ura` (lib) due to 7 previous errors; 29 warnings emitted
```
## cargo 尾部
```
warning: value assigned to `all_events_count` is never read
     --> src/lib.rs:27811:37
      |
27811 |       let mut all_events_count: i32 = 0;
      |                                       ^ this value is reassigned later and never used
...
27850 | /             all_events_count = conn
27851 | |                 .query_row("SELECT COUNT(*) FROM single_mode_story_data", [], |r| {
27852 | |                     r.get(0)
27853 | |                 })
27854 | |                 .unwrap_or(0);
      | |_____________________________- `all_events_count` is overwritten here before the previous value is read

warning: unused variable: `ds_class`
     --> src/lib.rs:28340:9
      |
28340 |     let ds_class = get_class_from_object(ds_obj);
      |         ^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_ds_class`

warning: unused variable: `is_literal`
     --> src/lib.rs:29364:13
      |
29364 |         let is_literal = match field_get_flags {
      |             ^^^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_is_literal`

Some errors have detailed explanations: E0061, E0308.
For more information about an error, try `rustc --explain E0061`.
warning: `hachimi_ura` (lib) generated 29 warnings
warning: hachimi_ura@3.30.0: SO embedded AI: umaai-matsuri=753b9d6ed5b8be133f4aaf5dbcd704f4e4610ad9 umaai-next=b2a97bcfd9b3a7ea715aa2b9504875f88e1542db
error: could not compile `hachimi_ura` (lib) due to 7 previous errors; 29 warnings emitted
```
## patch 尾部
```
  partner_dist #: 1
  mt_fix_person_dist(frame): 2
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
  init-ok blocks: 1
patched src/lib.rs: 1241282 -> 1241873 bytes
  bridge pub fn config_digest: 1
  bridge MATSURI_CFG_OVERRIDE: 3
  bridge distilled_overlay: 2
  lib MT_CFG_DIGEST: 3
  lib cfg_changed: 2
ci_patch24: all anchors ok
ci_patch25: embedded-only AI; file-based manual weights disabled
ci_patch27: OK  lib.rs 1240100 -> 1240080 字符（PENDING_REQ_BODY -> 有界 FIFO）
ci_patch28: OK  lib.rs 1240080 -> 1241515 字符（安装预算 24 + 页权限自检）
ci_patch29: OK  lib.rs 1241515 -> 1244058 字符（4 worker + 队列 32 + 503 背压）
ci_patch30: OK  lib.rs 1244058 -> 1244267 字符（事件 hook 改为原函数优先）
ci_patch31: OK  lib.rs 1244267 -> 1244485 字符（makemd5 / failure_rate 原函数优先）
ci_patch32: OK  lib.rs 1244485 -> 1244675 字符（compress/exec_training 原函数优先）
ci_patch33: OK  lib.rs 1244675 -> 1244584 字符（training hook 原函数优先）
ci_patch34: OK
ci_patch35: OK  lib.rs 1245505 -> 1246416 字符（/health 加 refactor 观测块）
ci_patch36: OK  lib.rs 1246416 -> 1246834 字符，auth_capture.rs 14441 -> 14479 字符
ci_turn_journal: 应用完成
```
## verify 尾部
```
```
