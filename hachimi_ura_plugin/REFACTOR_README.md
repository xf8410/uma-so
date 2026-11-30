# 重构收敛层（第 1 步：仅挂载）

> 本步只把 5 个新模块挂进 `lib.rs` 让其进编译流水线，**不改任何行为**。
> 行为替换在 ci_patch27（信号层 → 请求配对 → 布局表 → 拦截器注册表 → FFI 防护）。

# so 插件重构包 · 2026-11-30

对象：`hachimi_ura_plugin`（Rust cdylib，25,261 行 `lib.rs` + 12 模块 3,887 行，aarch64）。
目标：**功能零减损**前提下，提升兼容性（宿主多版本）、流畅性（回调热路径）、稳定性（崩溃面）。

## 1. 交付物

```
docs/REFACTOR_PLAN_20261130.md   六阶段重构蓝图（模型产出，逐节可执行）
refactor/src/signal_guard.rs     信号处置 + 恢复窗口 + 冷却 + altstack
refactor/src/hook_registry.rs     拦截器注册表 + 预算 + 页权限自检
refactor/src/inflight.rs          跨回调请求配对（两条路径 + 单测）
refactor/src/layout.rs            偏移描述表 + 带界解码 + 链式跳转（单测）
refactor/src/ffi_guard.rs         panic 隔离 + 原函数必调 + 定长日志环 + 采样
refactor/src/lib.rs               模块出口 + 健康检查片段
```

## 2. 旧实现 → 新模块 对照

| 旧实现（`src/lib.rs`） | 现状问题 | 新位置 |
|---|---|---|
| `init_crash_handler()` + `crash_signal_handler()` + `static mut SIGSEGV_JMP_BUF: [u8;200]` | `signal()` 覆盖处置不转发；劫持 SIGABRT/FPE；缓冲无对齐；无重入保护 | `signal_guard::install()` / `catch()` |
| `install_hook_safe()` + 59 个 `static mut ORIG_*` | 无预算、无回滚、页权限被跨页改动、原始指针散落 | `hook_registry::install_core()` + `HookSlot` |
| `static PENDING_REQ_BODY: Mutex<Option<Vec<u8>>>` | 全局单槽错配、`unwrap` 锁中毒、无上限 | `inflight::PendingSend` / `InflightTable` |
| 77 个裸偏移 + `read_field_value` / `read_ptr_at` | 版本更新静默读错；内联混淆数组当指针解引用 | `layout::Layout` + `field_i32` / `walk` |
| `catch_unwind` 包整段回调 + `format!` 日志 | panic 时原函数不再被调用；热路径每次堆分配 | `ffi_guard::hook_guard!` / `RingLog` |

## 3. 接入批次（每批独立编译、独立回滚）

| 批 | 改什么 | 验收 | 回滚 |
|---|---|---|---|
| B1 | 换 `signal_guard`：只接管 SIGSEGV/SIGBUS，链式转发 | 未登记线程触发页故障 → 旧处理器被调用（父进程看 `WTERMSIG`）；登记线程 → 恢复且业务不断 | 还原 `init_crash_handler` |
| B2 | 换 `hook_registry`：核心 6 项进注册表，其余改按需 | 安装前后 maps 里目标页与两侧页权限不变；未装的 hook `orig()==0` 时业务走原逻辑 | 还原 `install_hook_safe` 调用点 |
| B3 | 换 `inflight`：压缩/发送两处改 `PendingSend` | 并发 20 请求无错配；超长 body 被拒但业务成功 | 还原 `PENDING_REQ_BODY` |
| B4 | 换 `layout`：先搬 `Turn/TotalTurnNum/Speed/Stamina/CharaEffectIdArray` 五项 | 同一马娘带状态（`charaEffects=[47]`）×`/summary`、`/api/ai/frame` 均不崩且数值与原值一致 | 还原字段读取 |
| B5 | 换 `ffi_guard`：回调改 `hook_guard!`，日志改 `RingLog` | 人为注入 panic 后原方法仍被调用一次；回调 p99 不劣于基线 | 还原回调 |
| B6 | 收目录：按规划「阶段6」逐链迁移，`lib.rs` 只留薄壳 | 每批 `llvm-readelf --dyn-syms` 导出集合不变 | 上一批 |

## 4. 编译与验证

```sh
# 本包无独立 Cargo.toml，作为模块并入现有 crate 后：
cargo build --release --target aarch64-linux-android
cargo test --lib refactor::            # 单元测试：inflight/layout/ffi_guard
llvm-readelf --dyn-syms --wide target/aarch64-linux-android/release/libhachimi_ura.so | sort > new.txt
diff -u old.txt new.txt                # 必须为空
```

**未验证项（必须由 CI 补）**：本包在手机上生成，环境无 `cargo`/`rustc`，**未经过编译**。
接入前先跑 `cargo check`，重点看三处平台相关断言：
1. `signal_guard` 的 `SigJmpBuf([u8;256])` 是否 `>= sizeof(sigjmp_buf)`（bionic aarch64 实测 200）；
2. `libc::sigaction` 字段名与 `sa_flags` 常量在目标 NDK 版本下的可用性；
3. `layout::LAYOUT_DEFAULT` 的占位偏移必须替换成实测值，否则一律返回 `NoSuchField`。

## 5. 本次刻意不做的事

- 不改任何导出符号名与签名（`#[no_mangle] extern "C"` 一个没动）。
- 不改端点集合、日志格式、配置文件格式。
- 不新增依赖（只用 `std` + 已在依赖表里的 `libc`）。
- 不动 `matsuri_*` 业务算法。

## 6. 已知遗留

1. `layout` 的 `walk` 需要调用方提供 `deref`（把宿主地址变成切片）。接入时这个闭包必须放在 `signal_guard::catch` 内，否则恢复窗口不生效。
2. `hook_registry` 的 `CORE_SLOTS`/`LAZY_SLOTS` 需要按实际清单填（现状 14 个开机 hook 里只有 6 个该常驻，其余 8 个必须改成端点开关）。
3. `inflight` 路径 B 的 `try_lock` 只保证"不等待锁"，不保证回调总耗时上界——最后一个 `Arc` 的析构仍可能落在回调线程。

## 7. 放置方式二选一

- **方式 A（推荐）**：把 5 个 `.rs` 直接放到 `hachimi_ura_plugin/src/` 下，在 crate 根写
  `mod signal_guard; mod hook_registry; mod inflight; mod layout; mod ffi_guard;`
  —— 此时 `hook_guard!` 里的 `$crate::ffi_guard::` 路径正确。
- **方式 B**：整体作为 `src/refactor/` 子目录接入，则需把 `ffi_guard.rs` 宏里的
  `$crate::ffi_guard::guard_observe` 改成 `$crate::refactor::ffi_guard::guard_observe`。
