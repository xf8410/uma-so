# CI 最近一次失败日志

- run: 46436369619
- sha: 4700ed076480ca39f28bbf1c3f8ff9d93eea9fb7

## 大小
```
```
## cargo error
```
285:error[E0425]: cannot find type `AtomicUsize` in this scope
286-   --> src/signal_guard.rs:180:20
287-    |
288-180 | static LEGACY_BUF: AtomicUsize = AtomicUsize::new(0);
289-    |                    ^^^^^^^^^^^ not found in this scope
290-    |
291-help: consider importing this type alias
292-    |
293- 16 + use std::sync::atomic::AtomicUsize;
294-    |
295-
296:error[E0433]: cannot find type `AtomicUsize` in this scope
297-   --> src/signal_guard.rs:180:34
298-    |
299-180 | static LEGACY_BUF: AtomicUsize = AtomicUsize::new(0);
300-    |                                  ^^^^^^^^^^^ use of undeclared type `AtomicUsize`
301-    |
302-help: consider importing this type alias
303-    |
304- 16 + use std::sync::atomic::AtomicUsize;
305-    |
306-
--
330:error[E0605]: non-primitive cast: `fn(i32, i32)` as `extern "C" fn(i32, *mut siginfo_t, *mut c_void)`
331-   --> src/signal_guard.rs:383:19
332-    |
333-383 |     let handler = on_fatal as extern "C" fn(c_int, *mut libc::siginfo_t, *mut c_void);
334-    |                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ invalid cast
335-
336:error[E0512]: cannot transmute between types of different sizes, or dependently-sized types
337-  --> src/ffi_guard.rs:59:20
338-   |
339-59 |     let typed: F = core::mem::transmute(orig);
340-   |                    ^^^^^^^^^^^^^^^^^^^^
341-   |
342-   = note: source type: `usize` (64 bits)
343-   = note: target type: `F` (this type does not have a fixed size)
344-
345-warning: unnecessary `unsafe` block
346-   --> src/hook_registry.rs:105:18
--
557:error: could not compile `hachimi_ura` (lib) due to 4 previous errors; 29 warnings emitted
```
## cargo 尾部
```

warning: value assigned to `all_events_count` is never read
     --> src/lib.rs:27548:37
      |
27548 |       let mut all_events_count: i32 = 0;
      |                                       ^ this value is reassigned later and never used
...
27587 | /             all_events_count = conn
27588 | |                 .query_row("SELECT COUNT(*) FROM single_mode_story_data", [], |r| {
27589 | |                     r.get(0)
27590 | |                 })
27591 | |                 .unwrap_or(0);
      | |_____________________________- `all_events_count` is overwritten here before the previous value is read

warning: unused variable: `ds_class`
     --> src/lib.rs:28077:9
      |
28077 |     let ds_class = get_class_from_object(ds_obj);
      |         ^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_ds_class`

warning: unused variable: `is_literal`
     --> src/lib.rs:29099:13
      |
29099 |         let is_literal = match field_get_flags {
      |             ^^^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_is_literal`

Some errors have detailed explanations: E0425, E0433, E0512, E0605.
For more information about an error, try `rustc --explain E0425`.
warning: `hachimi_ura` (lib) generated 29 warnings
error: could not compile `hachimi_ura` (lib) due to 4 previous errors; 29 warnings emitted
```
## patch 尾部
```
  decide() anchor: 1 处
  decide() http anchor: 1 处
patched src/lib.rs: 1216397 -> 1223298 bytes
  fn mt_collect_partners: 1
  fn mt_fix_person_dist: 1
  partner_dist #: 1
  mt_fix_person_dist(frame): 2
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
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
```
## verify 尾部
```
```
