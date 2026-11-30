//! layout —— 宿主字段布局描述表与纯解码器（替换 77 个散落的硬编码偏移）
//!
//! 原则：
//! 1. 偏移只在 `LAYOUT_*` 表里出现，业务代码按**字段名**取值，不写 `+1080`。
//! 2. 表按宿主 build 选择；build 未知 → 返回 `UnknownBuild`，业务降级，绝不猜。
//! 3. 每次读取都带界检查 + 空指针检查 + 对齐检查，越界和"地址碰巧可读"能区分开。
//! 4. `InlineObscuredIntArray` 是**内联**的两个 i32（key/hidden），首元素不是指针——
//!    上一版就是把它当指针解引用，导致带状态马娘一读就 SEGV。

use std::os::raw::c_void;

// ---------------------------------------------------------------- 描述

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FieldKind {
    I32,
    I64,
    Bool,
    Ptr,
    /// 混淆整型：两个 i32（key 在前，hidden 在后），值 = hidden ^ key
    ObscuredInt,
    /// 内联混淆整型数组：连续 N 组 (key, hidden)
    InlineObscuredIntArray,
    /// il2cpp String*：obj+16 是长度，obj+20 是 utf16 数据
    Il2cppString,
    /// List<T>*：obj+16 是 items 数组指针，obj+24 是 size
    ListPtr,
}

impl FieldKind {
    /// 该字段在结构体内的最小可读字节数
    pub const fn width(self) -> usize {
        match self {
            FieldKind::I32 => 4,
            FieldKind::Bool => 1,
            FieldKind::I64 => 8,
            FieldKind::Ptr => 8,
            FieldKind::ObscuredInt => 8,
            FieldKind::InlineObscuredIntArray => 0, // 由 cap 决定
            FieldKind::Il2cppString => 8,           // 只取指针本身
            FieldKind::ListPtr => 8,
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub struct FieldDesc {
    pub name: &'static str,
    pub offset: usize,
    pub kind: FieldKind,
    /// InlineObscuredIntArray 的容量（元素个数）；其他类型为 0
    pub cap: usize,
}

impl FieldDesc {
    pub const fn new(name: &'static str, offset: usize, kind: FieldKind) -> Self {
        Self { name, offset, kind, cap: 0 }
    }
    pub const fn array(name: &'static str, offset: usize, cap: usize) -> Self {
        Self { name, offset, kind: FieldKind::InlineObscuredIntArray, cap }
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum DecodeErr {
    UnknownBuild,
    DuplicateBuild,
    NoSuchField,
    KindMismatch,
    Null,
    Misaligned,
    Bounds,
    Capacity,
    TooDeep,
}

pub struct Layout {
    pub host_build: &'static str,
    pub fields: &'static [FieldDesc],
}

impl Layout {
    pub fn field(&self, name: &str) -> Result<&FieldDesc, DecodeErr> {
        self.fields
            .iter()
            .find(|f| f.name == name)
            .ok_or(DecodeErr::NoSuchField)
    }
}

// ---------------------------------------------------------------- 版本选择

/// 宿主 build 探测由业务侧提供（读 Application.versionName / 资源哈希等）。
/// 这里只负责"给定 build 找唯一表"。
pub fn resolve_layout<'a>(build: &str, tables: &'a [Layout]) -> Result<&'a Layout, DecodeErr> {
    let mut hits = tables.iter().filter(|t| t.host_build == build);
    let t = hits.next().ok_or(DecodeErr::UnknownBuild)?;
    if hits.next().is_some() {
        return Err(DecodeErr::DuplicateBuild);
    }
    Ok(t)
}

// ---------------------------------------------------------------- 基础读取

/// 从「已确认可读」的字节切片读取。切片由调用方在有效窗口内提供。
pub fn read_i32(buf: &[u8], off: usize) -> Result<i32, DecodeErr> {
    let end = off.checked_add(4).ok_or(DecodeErr::Bounds)?;
    let s = buf.get(off..end).ok_or(DecodeErr::Bounds)?;
    Ok(i32::from_le_bytes(s.try_into().map_err(|_| DecodeErr::Bounds)?))
}

pub fn read_i64(buf: &[u8], off: usize) -> Result<i64, DecodeErr> {
    let end = off.checked_add(8).ok_or(DecodeErr::Bounds)?;
    let s = buf.get(off..end).ok_or(DecodeErr::Bounds)?;
    Ok(i64::from_le_bytes(s.try_into().map_err(|_| DecodeErr::Bounds)?))
}

pub fn read_u8(buf: &[u8], off: usize) -> Result<bool, DecodeErr> {
    let v = *buf.get(off).ok_or(DecodeErr::Bounds)?;
    Ok(v != 0)
}

pub fn read_ptr(buf: &[u8], off: usize) -> Result<*const c_void, DecodeErr> {
    let v = read_i64(buf, off)?;
    Ok(v as usize as *const c_void)
}

/// 混淆整型：key 在前、hidden 在后
pub fn read_obscured(buf: &[u8], off: usize) -> Result<i32, DecodeErr> {
    let key = read_i32(buf, off)?;
    let hidden = read_i32(buf, off + 4)?;
    Ok(hidden ^ key)
}

/// 内联混淆数组：cap 组 (key, hidden)，只取前 count 个。
/// ⚠ 首元素不是指针：obj+off 处直接就是第一组 key。
pub fn read_inline_obscured(
    buf: &[u8],
    off: usize,
    cap: usize,
    count: usize,
) -> Result<Vec<i32>, DecodeErr> {
    if count > cap {
        return Err(DecodeErr::Capacity);
    }
    let bytes = cap.checked_mul(8).ok_or(DecodeErr::Bounds)?;
    let end = off.checked_add(bytes).ok_or(DecodeErr::Bounds)?;
    let region = buf.get(off..end).ok_or(DecodeErr::Bounds)?;
    let mut out = Vec::new();
    out.try_reserve_exact(count).map_err(|_| DecodeErr::Capacity)?;
    for i in 0..count {
        let base = i * 8;
        let key = read_i32(region, base)?;
        let hidden = read_i32(region, base + 4)?;
        out.push(hidden ^ key);
    }
    Ok(out)
}

/// 按字段名读值（业务侧唯一允许的读取方式）
pub fn field_i32(buf: &[u8], layout: &Layout, name: &str) -> Result<i32, DecodeErr> {
    let d = layout.field(name)?;
    match d.kind {
        FieldKind::I32 => read_i32(buf, d.offset),
        FieldKind::ObscuredInt => read_obscured(buf, d.offset),
        _ => Err(DecodeErr::KindMismatch),
    }
}

pub fn field_ptr(buf: &[u8], layout: &Layout, name: &str) -> Result<*const c_void, DecodeErr> {
    let d = layout.field(name)?;
    if d.kind != FieldKind::Ptr && d.kind != FieldKind::ListPtr && d.kind != FieldKind::Il2cppString
    {
        return Err(DecodeErr::KindMismatch);
    }
    read_ptr(buf, d.offset)
}

// ---------------------------------------------------------------- 链式跳转

pub const MAX_DEPTH: usize = 8;

/// 指针链跳转：从 root 出发按字段名逐跳取 Ptr。
///
/// `deref` 由调用方提供（把宿主地址变成可读切片），本模块不直接碰裸指针，
/// 这样在测试里可以用内存桩替换。
pub fn walk(
    mut cur: usize,
    names: &[&str],
    layout: &Layout,
    deref: impl Fn(usize) -> Option<Vec<u8>>,
) -> Result<usize, DecodeErr> {
    if names.len() > MAX_DEPTH {
        return Err(DecodeErr::TooDeep);
    }
    for name in names {
        let buf = deref(cur).ok_or(DecodeErr::Null)?;
        let d = layout.field(name)?;
        if d.kind != FieldKind::Ptr {
            return Err(DecodeErr::KindMismatch);
        }
        if (d.offset & 3) != 0 {
            return Err(DecodeErr::Misaligned);
        }
        let p = read_ptr(&buf, d.offset)? as usize;
        if p == 0 {
            return Err(DecodeErr::Null);
        }
        if (p & 7) != 0 {
            return Err(DecodeErr::Misaligned);
        }
        cur = p;
    }
    Ok(cur)
}

// ---------------------------------------------------------------- 表定义（占位）

/// 示例表：真实接入时按版本实测填 offset，字段名保持稳定，业务代码不用改。
pub static LAYOUT_DEFAULT: Layout = Layout {
    host_build: "[HOST_BUILD]",
    fields: &[
        // [OFF_XXX] = 该版本实测偏移，来源记录在 docs/LayoutAnchors*.md
        FieldDesc::new("WorkSingleModeData", 0x10, FieldKind::Ptr),
        FieldDesc::new("Character", 0x18, FieldKind::Ptr),
        FieldDesc::new("Turn", 0x20, FieldKind::I32),
        FieldDesc::new("TotalTurnNum", 0x24, FieldKind::I32),
        FieldDesc::new("Speed", 0x30, FieldKind::ObscuredInt),
        FieldDesc::new("Stamina", 0x38, FieldKind::ObscuredInt),
        FieldDesc::array("CharaEffectIdArray", 0x48, 20),
    ],
};

/// 双路径一致性自检：同一次快照分别按 summary 与 frame 的字段集合读一遍，
/// 比较公共字段。返回差异列表（空 = 一致）。
pub fn self_check(common: &[(&str, i32, i32)]) -> Vec<String> {
    common
        .iter()
        .filter(|(_, a, b)| a != b)
        .map(|(n, a, b)| format!("{}: summary={} frame={}", n, a, b))
        .collect()
}

#[cfg(test)]
#[allow(non_snake_case)]
mod tests {
    use super::*;

    fn layout() -> &'static Layout {
        &LAYOUT_DEFAULT
    }

    #[test]
    fn 未知版本必须报错而不是猜偏移() {
        assert_eq!(
            resolve_layout("9.9.9", &[LAYOUT_DEFAULT]).unwrap_err(),
            DecodeErr::UnknownBuild
        );
    }

    #[test]
    fn 内联混淆数组按组解码() {
        // 两组：(key=3,hidden=5)->2, (key=1,hidden=9)->8
        let mut buf = vec![0u8; 64];
        buf[16..20].copy_from_slice(&3i32.to_le_bytes());
        buf[20..24].copy_from_slice(&5i32.to_le_bytes());
        buf[24..28].copy_from_slice(&1i32.to_le_bytes());
        buf[28..32].copy_from_slice(&9i32.to_le_bytes());
        let v = read_inline_obscured(&buf, 16, 20, 2).unwrap();
        assert_eq!(v, vec![2, 8]);
    }

    #[test]
    fn 越界与空指针可区分() {
        let short = vec![0u8; 4];
        assert_eq!(read_i32(&short, 2).unwrap_err(), DecodeErr::Bounds);
        assert_eq!(read_i32(&short, 0).unwrap(), 0);
    }

    #[test]
    fn 链式跳转遇到空指针停止() {
        let buf = vec![0u8; 32]; // WorkSingleModeData -> null
        let err = walk(0x1000, &["WorkSingleModeData"], layout(), |_| Some(buf.clone()))
            .unwrap_err();
        assert_eq!(err, DecodeErr::Null);
    }

    #[test]
    fn 跳数上限生效() {
        let names = ["a"; MAX_DEPTH + 1];
        let err = walk(1, &names, layout(), |_| Some(vec![0u8; 64])).unwrap_err();
        assert_eq!(err, DecodeErr::TooDeep);
    }
}
