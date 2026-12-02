use std::{env, path::Path, process::Command};

fn rev(dir: &Path, name: &str) -> String {
    let out = Command::new("git").arg("-C").arg(dir).args(["rev-parse", "--verify", name]).output().expect("git required for Matsuri build provenance");
    assert!(out.status.success(), "missing revision {name} in {}", dir.display());
    String::from_utf8(out.stdout).unwrap().trim().to_owned()
}

fn main() {
    if env::var_os("CARGO_FEATURE_MATSURI").is_none() { return; }
    let root = Path::new("../vendor/matsuri");
    // Source archives used outside CI may not carry Git metadata.
    if !root.join(".git").exists() && env::var_os("GITHUB_ACTIONS").is_none() { return; }
    let ai = rev(root, "HEAD");
    let engine = rev(&root.join("umaai_next"), "HEAD");
    let expected = rev(root, "HEAD:umaai_next");
    assert_eq!(engine, expected, "engine checkout differs from the revision selected by Matsuri");
    println!("cargo:warning=SO embedded AI: umaai-matsuri={ai} umaai-next={engine}");
    if let Some(path) = env::var_os("GITHUB_STEP_SUMMARY") {
        use std::io::Write;
        let mut f = std::fs::OpenOptions::new().append(true).open(path).expect("open Actions summary");
        writeln!(f, "Embedded AI sources: `umaai-matsuri@{ai}` / `umaai-next@{engine}`").expect("write Actions summary");
    }
}