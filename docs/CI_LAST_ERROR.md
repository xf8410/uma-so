# CI 最近一次失败日志

- run: 46873964789
- sha: 1fc8fe9ccc4d077c09b7d1899aaac3bcd81475ce

## 大小
```
```
## cargo error
```
```
## cargo 尾部
```
```
## patch 尾部
```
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
ci_patch25: embedded-only AI; file-based manual weights disabled
ci_patch26: OK  lib.rs 1222038 -> 1222167 字符，挂载 signal_guard,ffi_guard,inflight,hook_registry,layout
ci_patch27: OK  lib.rs 1222167 -> 1222147 字符（PENDING_REQ_BODY -> 有界 FIFO）
ci_patch28: OK  lib.rs 1222147 -> 1223582 字符（安装预算 24 + 页权限自检）
ci_patch29: OK  lib.rs 1223582 -> 1226125 字符（4 worker + 队列 32 + 503 背压）
ci_patch30: OK  lib.rs 1226125 -> 1226334 字符（事件 hook 改为原函数优先）
ci_patch31: OK  lib.rs 1226334 -> 1226552 字符（makemd5 / failure_rate 原函数优先）
ci_patch32: OK  lib.rs 1226552 -> 1226742 字符（compress/exec_training 原函数优先）
ci_patch33: OK  lib.rs 1226742 -> 1226651 字符（training hook 原函数优先）
ci_patch34: OK
ci_patch35: OK  lib.rs 1224610 -> 1225521 字符（/health 加 refactor 观测块）
ci_patch36: OK  lib.rs 1225521 -> 1225939 字符，auth_capture.rs 14441 -> 14479 字符
```
## verify 尾部
```
```
