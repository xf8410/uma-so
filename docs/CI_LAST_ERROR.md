# CI 最近一次失败日志

- run: 46452987977
- sha: 2fab7ac8b73e69897970774a308efb93194b2fa9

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
::error::ci_patch36: 残留旧写法: body_hex: String
```
## verify 尾部
```
```
