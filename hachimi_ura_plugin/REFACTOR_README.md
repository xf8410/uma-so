# 重构收敛层（ci_patch26–34）

> 目的：在**不改导出符号、不改端点集合、不改配置格式**的前提下，把散落的不安全写法
> 逐条收进可验证边界。每一步都是独立可回滚的 patch，CI 全绿才进下一步。

## 模块（ci_patch26 挂载，纯新增，零外部依赖）

| 文件 | 职责 |
|---|---|
| `src/signal_guard.rs` | sigaction 保存/链式转发、同线程恢复窗口、冷却、altstack、统计 |
| `src/ffi_guard.rs` | panic 隔离、原函数必调、定长日志环、采样、有界观测队列 |
| `src/inflight.rs` | 请求体有界 FIFO、在途表（身份随数据）、单测 |
| `src/hook_registry.rs` | 拦截器注册表、安装预算、页权限自检、后端抽象 |
| `src/layout.rs` | 字段布局描述表、带界解码、链式跳转、内联混淆数组 |

## 行为改动（按落地顺序）

| 补丁 | 改了什么 | 修的故障 |
|---|---|---|
| `27` | `PENDING_REQ_BODY` 全局单槽 → `BodyQueue` 有界 FIFO(8) | 压缩/发送跨线程时后到覆盖先到，抓包记到别的请求；锁中毒 panic 穿 FFI |
| `28` | `install_hook_safe` 加预算(24) + 装前装后 `/proc/self/maps` 页权限比对 | 故障 #9：hook 撑满 trampoline 页 → 跨页 mprotect 把宿主引用表页改成只读 |
| `29` | HTTP per-request spawn → 4 worker + 队列 32 + 满则 503 | `/il2cpp/dump` 类端点在并发下把线程数打爆，无背压 |
| `30` | `event_choice_hook_handler` 原函数前置 | 观测 panic → 原方法不执行 → 事件选项界面卡死 |
| `31` | `makemd5` / `failure_rate` 原函数优先 + 返回值透传 | md5 panic 返回 null 作废请求；failure_rate panic 返回 0 = "失败率0%，比赛必胜" |
| `32` | `compress_request` / `exec_training` 观测与业务分离 | 读请求体 panic → 压缩返回 null，请求作废 |
| `33` | `training_hook_handler` 原函数优先 | 状态锁 panic → 返回 null，训练结果对象丢失 |
| `34` | `push_to_app` 两处调用加 catch_unwind | push 线程一次 panic 永久停更，悬浮窗数据冻在最后一帧 |

`unity_send_hook_handler` 检查后本来就是正确顺序（原函数在外、观测在守卫内），未改动。

## 回滚

改 `ci_patch26.py` 里的 `CHAIN` 元组：删掉对应项即可，lib.rs 完全还原到该项之前的状态。
整层回滚：从 `ci_patch25.py` 末尾删掉 `_chain_26()` 调用。

## 未完成（阻塞在数据 / 契约上，不是没做）

1. **布局表版本化**：`layout.rs` 的 `LAYOUT_DEFAULT` 只有占位偏移。77 个裸偏移要迁过来，
   需要 2.33.2 实测值（`WorkSingleModeData` / `Character` 链、`_charaEffectIdArray`、
   `_raceHistoryInfoList`）。填错会静默读错，比现状更危险，所以留空。
2. **`MD5_LOG` 热路径**：改环形缓冲会动 `/api/md5log` 的返回形状，属于契约变更。
3. **偏移一致性 CI 检查**：需要先决定"裸偏移白名单"的边界，否则误报太多。

## 已知边界（写进代码注释，也写在这里）

- `signal_guard::catch()` 只兜同步故障，且闭包内不允许持有需要 Drop 的对象（longjmp 会跳过析构）。
- `hook_registry` 的页权限比对只比较目标页与两侧各一页的**权限位**，不比较地址范围；
  前后快照也无法证明安装过程中没改过权限，只是能抓到"改完没恢复"这种残留。
- `inflight` 的 `try_lock` 只保证"不等待锁"，不保证回调总耗时上界。
