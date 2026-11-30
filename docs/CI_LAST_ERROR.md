# CI 最近一次失败日志

- run: 46340114009
- sha: f090b9ecffccf6408a15090f792c0d6e81541a22

## 大小
```
```
## cargo error
```
308:error[E0308]: mismatched types
512:error: could not compile `hachimi_ura` (lib) due to 1 previous error; 26 warnings emitted
```
## cargo 尾部
```
      |                    help: remove this `mut`

warning: value assigned to `all_events_count` is never read
     --> src/lib.rs:27539:37
      |
27539 |       let mut all_events_count: i32 = 0;
      |                                       ^ this value is reassigned later and never used
...
27578 | /             all_events_count = conn
27579 | |                 .query_row("SELECT COUNT(*) FROM single_mode_story_data", [], |r| {
27580 | |                     r.get(0)
27581 | |                 })
27582 | |                 .unwrap_or(0);
      | |_____________________________- `all_events_count` is overwritten here before the previous value is read

warning: unused variable: `ds_class`
     --> src/lib.rs:28068:9
      |
28068 |     let ds_class = get_class_from_object(ds_obj);
      |         ^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_ds_class`

warning: unused variable: `is_literal`
     --> src/lib.rs:29090:13
      |
29090 |         let is_literal = match field_get_flags {
      |             ^^^^^^^^^^ help: if this is intentional, prefix it with an underscore: `_is_literal`

For more information about this error, try `rustc --explain E0308`.
warning: `hachimi_ura` (lib) generated 26 warnings
error: could not compile `hachimi_ura` (lib) due to 1 previous error; 26 warnings emitted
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
patched src/lib.rs: 1216397 -> 1223177 bytes
  fn mt_collect_partners: 1
  fn mt_fix_person_dist: 1
  partner_dist #: 1
  mt_fix_person_dist(frame): 1
ci_patch23: all anchors ok
patched src/matsuri_bridge.rs: 35851 -> 37260 bytes
  need_init blocks: 1
  init-ok blocks: 1
patched src/lib.rs: 1223177 -> 1223702 bytes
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
