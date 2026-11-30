# CI 最近一次失败日志

- run: 46341325947
- sha: 0e9ce7650290ed50d0ba0858f2f8cb7856c451d3

## 大小
```
```
## cargo error
```
1189:error: atomic loads cannot have `Release` or `AcqRel` ordering
1190-    --> src/lib.rs:8600:75
1191-     |
1192-8600 |     let cfg_changed = cfg_digest != 0 && cfg_digest != MT_CFG_DIGEST.load(Release);
1193-     |                                                                           ^^^^^^^
1194-     |
1195-     = help: consider using ordering modes `Acquire`, `SeqCst` or `Relaxed`
1196-     = note: `#[deny(invalid_atomic_ordering)]` on by default
1197-
1198-warning: direct cast of function item into an integer
1199-    --> src/lib.rs:8910:79
--
2401:error: could not compile `hachimi_ura` (lib) due to 1 previous error; 205 warnings emitted
```
## cargo 尾部
```
      |
28461 |         &raw mut ORIG_FAILURE_RATE_PROLOGUE,
      |          +++

warning: direct cast of function item into an integer
     --> src/lib.rs:28495:28
      |
28495 |         exec_training_hook as usize,
      |                            ^^^^^^^^
      |
help: first cast to a pointer `as *const ()`
      |
28495 |         exec_training_hook as *const () as usize,
      |                            ++++++++++++

warning: creating a mutable reference to mutable static
     --> src/lib.rs:28496:9
      |
28496 |         &mut ORIG_EXEC_TRAINING_PROLOGUE,
      |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable reference to mutable static
      |
      = note: mutable references to mutable statics are dangerous; it's undefined behavior if any other pointer to the static is used or if any other reference is created for the static while the mutable reference lives
      = note: for more information, see <https://doc.rust-lang.org/edition-guide/rust-2024/static-mut-references.html>
help: use `&raw mut` instead to create a raw pointer
      |
28496 |         &raw mut ORIG_EXEC_TRAINING_PROLOGUE,
      |          +++

warning: `hachimi_ura` (lib) generated 205 warnings
error: could not compile `hachimi_ura` (lib) due to 1 previous error; 205 warnings emitted
```
## patch 尾部
```
  fn mt_read_omakase_preference_skills: 1
  fn mt_read_chara_skill_state: 1
  fn mt_extract_live_event_choice_skills: 1
  fn mt_event_skill_diag_json: 1
  /api/ai/eventskill: 3
  pref_tier2: 1
  pref_tie_native: 1
ci_patch21: all anchors ok
  decide() anchor: 1 处
patched src/lib.rs: 1216397 -> 1223243 bytes
  fn mt_collect_partners: 1
  fn mt_fix_person_dist: 1
  partner_dist #: 1
  mt_fix_person_dist(frame): 1
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
  init-ok blocks: 1
patched src/lib.rs: 1223243 -> 1223768 bytes
  bridge pub fn config_digest: 1
  bridge MATSURI_CFG_OVERRIDE: 3
  bridge distilled_overlay: 2
  lib MT_CFG_DIGEST: 3
  lib cfg_changed: 2
ci_patch24: all anchors ok
```
## verify 尾部
```
```
