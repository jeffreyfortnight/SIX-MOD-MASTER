"use strict";
/**
 * Minimal, dependency-free ZIP reader/extractor (methods 0=stored, 8=deflate).
 * Pure Node so it works identically in `node --test` and inside the packaged Electron main process
 * (no `tar`/`powershell` child processes, no asar path issues).
 *
 * Only extracts files explicitly matched by `match(fileName)` to an explicit destination file name
 * supplied by the caller — never trusts archive paths as disk paths (zip-slip safe by construction).
 */

const fs = require("node:fs");
const path = require("node:path");
const zlib = require("node:zlib");

// Pure-JS fallback for runtimes where zlib.crc32 is unavailable (Electron's Node 20/22.0).
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
function crc32Of(buf) {
  if (typeof zlib.crc32 === "function") return (zlib.crc32(buf) >>> 0) >>> 0;
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function listZipEntries(zipPath) {
  const fd = fs.openSync(zipPath, "r");
  try {
    const stat = fs.fstatSync(fd);
    const tailLen = Math.min(stat.size, 65557);
    const tail = Buffer.alloc(tailLen);
    fs.readSync(fd, tail, 0, tailLen, stat.size - tailLen);
    let eocd = -1;
    for (let i = tail.length - 22; i >= 0; i--) {
      if (tail.readUInt32LE(i) === 0x06054b50) {
        eocd = i;
        break;
      }
    }
    if (eocd < 0) throw new Error("not a ZIP archive (EOCD record not found)");
    const count = tail.readUInt16LE(eocd + 10);
    const cdSize = tail.readUInt32LE(eocd + 12);
    const cdOffset = tail.readUInt32LE(eocd + 16);
    if (cdOffset + cdSize > stat.size) throw new Error("ZIP central directory out of bounds");
    const cd = Buffer.alloc(cdSize);
    fs.readSync(fd, cd, 0, cdSize, cdOffset);
    const entries = [];
    let p = 0;
    for (let i = 0; i < count; i++) {
      if (p + 46 > cd.length || cd.readUInt32LE(p) !== 0x02014b50) {
        throw new Error("corrupt ZIP central directory entry");
      }
      const method = cd.readUInt16LE(p + 10);
      const crc32 = cd.readUInt32LE(p + 16);
      const compressedSize = cd.readUInt32LE(p + 20);
      const uncompressedSize = cd.readUInt32LE(p + 24);
      const nameLen = cd.readUInt16LE(p + 28);
      const extraLen = cd.readUInt16LE(p + 30);
      const commentLen = cd.readUInt16LE(p + 32);
      const localOffset = cd.readUInt32LE(p + 42);
      const name = cd.subarray(p + 46, p + 46 + nameLen).toString("utf8");
      entries.push({ name, method, crc32, compressedSize, uncompressedSize, localOffset });
      p += 46 + nameLen + extraLen + commentLen;
    }
    return { entries, readEntry };
  } finally {
    fs.closeSync(fd);
  }

  function readEntry(entry) {
    if (entry.method !== 0 && entry.method !== 8) {
      throw new Error(`unsupported ZIP compression method ${entry.method} for ${entry.name}`);
    }
    if (entry.uncompressedSize > 1024 * 1024 * 1024) {
      throw new Error(`ZIP entry too large: ${entry.name}`);
    }
    const fd2 = fs.openSync(zipPath, "r");
    try {
      const lh = Buffer.alloc(30);
      fs.readSync(fd2, lh, 0, 30, entry.localOffset);
      if (lh.readUInt32LE(0) !== 0x04034b50) throw new Error(`bad local header for ${entry.name}`);
      const ln = lh.readUInt16LE(26);
      const le = lh.readUInt16LE(28);
      const dataOff = entry.localOffset + 30 + ln + le;
      const comp = Buffer.alloc(entry.compressedSize);
      fs.readSync(fd2, comp, 0, entry.compressedSize, dataOff);
      const out = entry.method === 8 ? zlib.inflateRawSync(comp) : comp;
      if (out.length !== entry.uncompressedSize) {
        throw new Error(`ZIP entry size mismatch for ${entry.name}`);
      }
      if (crc32Of(out) !== (entry.crc32 >>> 0)) {
        throw new Error(`ZIP entry CRC32 mismatch for ${entry.name}`);
      }
      return out;
    } finally {
      fs.closeSync(fd2);
    }
  }
}

/**
 * Extract entries matched by `select(name)` into `outDir`.
 * `select` returns a safe basename to write (or falsy to skip). Duplicate basenames: last one wins only
 * when `overwrite` is true (default false -> throws on ambiguous duplicates).
 */
function extractZipSelected(zipPath, outDir, select, { overwrite = false } = {}) {
  const zip = listZipEntries(zipPath);
  fs.mkdirSync(outDir, { recursive: true });
  const planned = new Map();
  for (const entry of zip.entries) {
    if (entry.name.endsWith("/")) continue;
    const targetName = select(entry.name.replace(/\\/g, "/"));
    if (!targetName) continue;
    const safe = path.basename(targetName);
    if (!safe || safe === "." || safe === ".." || safe !== targetName) {
      throw new Error(`selector must return a plain file name (got ${targetName})`);
    }
    if (!overwrite && planned.has(safe)) {
      throw new Error(`ambiguous ZIP entries for ${safe}`);
    }
    planned.set(safe, entry);
  }
  const written = [];
  for (const [name, entry] of planned.entries()) {
    const buf = zip.readEntry(entry);
    fs.writeFileSync(path.join(outDir, name), buf);
    written.push(path.join(outDir, name));
  }
  return written;
}

module.exports = { listZipEntries, extractZipSelected };
