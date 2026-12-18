//! mkrpf — small RPF9 rebuild helper on vicerpf-core (local checkout, with the TOC-insertion patch).
//!
//!   mkrpf new <exe> <template.rpf> <out.rpf> <entry=file>...   delete every template entry, add these
//!   mkrpf mod <exe> <in.rpf>       <out.rpf> <entry=file>...   replace/add these, keep the rest
//!
//! Entry names: 16 hex digits = raw 64-bit name hash (no joaat); otherwise the game's naming rules.
//! Inputs are only read; output is written once and read back.
use anyhow::{bail, Context, Result};
use std::path::PathBuf;
use vicerpf_core::{exe::Exe, rpf::Archive, write};

fn resolve(exe: &Exe, name: &str) -> (u64, Option<u8>, Option<u32>) {
    let lower = name.to_ascii_lowercase();
    if lower.len() == 16 && lower.chars().all(|c| c.is_ascii_hexdigit()) {
        return (u64::from_str_radix(&lower, 16).unwrap(), None, None);
    }
    write::naming(exe, name)
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() == 5 && args[0] == "cat" {
        let exe = Exe::load(PathBuf::from(&args[1]).as_path())?;
        let a = Archive::open(&exe, PathBuf::from(&args[2]).as_path())?;
        let (name, ty, _) = resolve(&exe, &args[3]);
        let e = a.entries.iter().find(|e| e.name == name && (ty.is_none() || e.ty == ty)).context("no such entry")?;
        let bytes = a.read(&exe, e)?;
        std::fs::write(&args[4], &bytes)?;
        println!("{} bytes -> {}", bytes.len(), args[4]);
        return Ok(());
    }
    if args.len() < 5 || (args[0] != "new" && args[0] != "mod") {
        bail!("usage: mkrpf new|mod <exe> <in.rpf> <out.rpf> <entry=file>... | cat <exe> <archive> <entry> <out>");
    }
    let mode = args[0].as_str();
    let exe = Exe::load(PathBuf::from(&args[1]).as_path())?;
    let src = PathBuf::from(&args[2]);
    let out = PathBuf::from(&args[3]);
    let a = Archive::open(&exe, &src).with_context(|| format!("opening {}", src.display()))?;
    let delete: Vec<(u64, Option<u8>)> = if mode == "new" {
        a.entries.iter().map(|e| (e.name, e.ty)).collect()
    } else {
        Vec::new()
    };
    eprintln!("{mode}: {} entries in source, {} deleted", a.entries.len(), delete.len());
    let mut changes = Vec::new();
    for pair in &args[4..] {
        let (name, file) = pair.split_once('=').context("entry=file expected")?;
        let bytes = std::fs::read(file).with_context(|| format!("reading {file}"))?;
        let (hash, ty, hash32) = resolve(&exe, name);
        eprintln!("  {name}: name64={hash:016x} ty={ty:?} joaat={hash32:08x?} bytes={}", bytes.len());
        changes.push(write::Change { virt: None, name: hash, hash32, ty, bytes, raw: ty == Some(0) });
    }
    let edits = write::Edits { delete, rename: Vec::new() };
    if let Some(parent) = out.parent() { std::fs::create_dir_all(parent)?; }
    let tmp = PathBuf::from(format!("{}.partial", out.display()));
    {
        let mut f = std::io::BufWriter::new(std::fs::File::create(&tmp).with_context(|| format!("creating {}", tmp.display()))?);
        write::rebuild_edits(&exe, &a, changes, &edits, &mut f)?;
        use std::io::Write;
        f.flush()?;
    }
    std::fs::rename(&tmp, &out)?;
    let back = write::read_back(&exe, &out).with_context(|| format!("reading back {}", out.display()))?;
    let mut sorted = true;
    for w in back.entries.windows(2) {
        let key = |e: &vicerpf_core::rpf::Entry| e.hash32.map(|h| h as u64).unwrap_or(e.name);
        if key(&w[1]) < key(&w[0]) { sorted = false; }
    }
    println!("{} entries written to {}, sorted={}", back.entries.len(), out.display(), sorted);
    for e in &back.entries {
        if e.ty == Some(0) || e.hash32.is_none() || back.entries.len() < 30 {
            println!("  {:016x} ty={:?} joaat={:08x?} size={}", e.name, e.ty, e.hash32, e.size);
        }
    }
    Ok(())
}
