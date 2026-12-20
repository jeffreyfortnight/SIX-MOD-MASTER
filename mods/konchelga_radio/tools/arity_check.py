#!/usr/bin/env python3
"""tools/arity_check.py — оценка арности функции по коду и call-site (capstone), сессия 67 (D1).

Зачем: хук v0.5.4 `stream_ready 0x245BA80` объявил 1 аргумент, а функция берёт 8 (rcx, edx, r8, r9 +
стек: double, u32, u32, ptr) — detour потерял стековые аргументы и сломал звук ВСЕМ станциям
(прогоны 22/23). Правило после этого: арность проверяется ДО нового хука и фиксируется в гейте.

Два независимых измерения
--------------------------
A. **По телу функции (калибровка, авторитетно для гейта).** Win64: 5-й и далее аргументы лежат на
   стеке вызывающего: [entry_rsp + 0x28], [+0x30], ... (+8 на аргумент). Линейно дизассемблируем
   функцию, отслеживаем смещение кадра (push/pop/sub rsp, imm/lea rsp; rbp-кадр `mov rbp, rsp`),
   и ищем ЧТЕНИЯ памяти в области входящих стековых аргументов. Максимальный индекс = нижняя
   оценка числа аргументов. Функция, которая не читает стековые аргументы, имеет <= 4 аргументов.
   (Для 0x245BA80: чтения [rsp+0x480/0x488/0x490/0x498] при кадре 0x458 → rel 0x28..0x40 → 8.)
B. **По всем call-site (информационно).** Все прямые `E8 rel32` вызовы целевой RVA; перед каждым —
   какие регистры загружены (rcx/rdx/r8/r9) и какие слоты [rsp+0x20+8k] записаны после предыдущего
   вызова. Оговорка: компилятор использует [rsp+0x20..] и для собственных локальных переменных
   вызывающего, поэтому «со стеком» у call-site — верхняя граница, а не доказательство
   (пример: stream_pick 0x245E150 — 2 аргумента, но у 2 из 9 call-site есть записи [rsp+0x68]).

Правило гейта: `declared_args >= est_args_by_callee` (если калибровка нашла стековые аргументы).
Плюс для нового хука с >4 аргументами — 2-минутный stock-smoke прогон (только Flash FM).

Примеры
-------
  python tools/arity_check.py --exe C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe \
      --rva 0x245BA80 --rva 0x127320
  python tools/arity_check.py --exe ... --hooks ../vise/konchelga_runtime_hooks.c \
      --json ../evidence/hook-arity-callsites.json
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
import struct
import sys
from pathlib import Path

try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
except ImportError:  # pragma: no cover
    raise SystemExit("нужен capstone (pip install capstone)")

STACK_ARG0 = 0x28          # [entry_rsp + 0x28] = 5-й аргумент (после 4 регистровых + ret addr)
WIN_BYTES = 0x60
WIN_INSNS = 24
MEM_RE = re.compile(r"\[(rsp|rbp)(?:\s*([+-])\s*(0x[0-9a-fA-F]+))?\]")

REG_ALIASES = {
    "rcx": "rcx", "ecx": "rcx", "cl": "rcx",
    "rdx": "rdx", "edx": "rdx", "dl": "rdx",
    "r8": "r8", "r8d": "r8", "r8b": "r8",
    "r9": "r9", "r9d": "r9", "r9b": "r9",
}
STORE_MNEMS = {"mov", "movss", "movsd", "movups", "movaps", "movdqu", "movdqa", "movq",
               "vmovss", "vmovsd", "vmovups", "vmovaps", "vmovdqu", "vmovdqa", "vmovq", "vmovd"}


class PE:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.d = self.path.read_bytes()
        d = self.d
        if d[:2] != b"MZ":
            raise SystemExit(f"{path}: не PE")
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        if d[pe:pe + 4] != b"PE\0\0":
            raise SystemExit(f"{path}: нет PE-сигнатуры")
        nsec = struct.unpack_from("<H", d, pe + 6)[0]
        optsz = struct.unpack_from("<H", d, pe + 20)[0]
        opt = pe + 24
        magic = struct.unpack_from("<H", d, opt)[0]
        if magic != 0x20B:
            raise SystemExit(f"{path}: ожидался PE32+ (0x20B), получено 0x{magic:x}")
        self.image_base = struct.unpack_from("<Q", d, opt + 24)[0]
        sec = opt + optsz
        self.secs = []
        self.pdata = b""
        for i in range(nsec):
            o = sec + 40 * i
            name = d[o:o + 8].rstrip(b"\0").decode("ascii", "replace")
            vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
            ch = struct.unpack_from("<I", d, o + 36)[0]
            self.secs.append((name, va, vs, rp, rs, ch))
            if name == ".pdata":
                self.pdata = d[rp:rp + rs]
        self.starts: list[int] = []
        if self.pdata:
            n = len(self.pdata) // 12
            self.starts = [struct.unpack_from("<I", self.pdata, i * 12)[0] for i in range(n)]
        self.md = Cs(CS_ARCH_X86, CS_MODE_64)
        self.md.detail = False

    def r2o(self, rva: int) -> int:
        for name, va, vs, rp, rs, ch in self.secs:
            if va <= rva < va + max(vs, rs):
                return rp + (rva - va)
        raise KeyError(hex(rva))

    def read(self, rva: int, n: int) -> bytes:
        o = self.r2o(rva)
        return self.d[o:o + n]

    def func_range(self, rva: int):
        i = bisect.bisect_right(self.starts, rva) - 1
        if i < 0:
            return None
        b, e, _u = struct.unpack_from("<III", self.pdata, i * 12)
        if rva >= e:
            return None
        return b, e

    def call_sites(self, target: int) -> list[int]:
        res: list[int] = []
        for name, va, vs, rp, rs, ch in self.secs:
            if not (ch & 0x20000000):
                continue
            data = self.d[rp:rp + rs]
            pos = 0
            while True:
                j = data.find(b"\xE8", pos)
                if j < 0:
                    break
                pos = j + 1
                if j + 5 > len(data):
                    break
                rel = struct.unpack_from("<i", data, j + 1)[0]
                src = va + j
                if src + 5 + rel == target:
                    res.append(src)
        return sorted(res)

    def disasm_func(self, fstart: int, fend: int):
        o = self.r2o(fstart)
        return list(self.md.disasm(self.d[o:o + (fend - fstart)], fstart))


def _imm(s: str) -> int:
    s = s.strip()
    return int(s, 16) if s.lower().startswith("0x") else int(s)


def callee_stack_args(pe: PE, rva: int) -> dict:
    """Сколько входящих стековых аргументов читает сама функция (обход CFG с учётом кадра)."""
    fr = pe.func_range(rva)
    if fr is None:
        return {"est_args_by_callee": None, "error": "RVA не найдена в .pdata", "evidence": []}
    fstart, fend = fr
    max_k = 0
    ev = []
    frame_max = 0
    seen: set[int] = set()
    work: list[tuple[int, int, int | None]] = [(fstart, 0, None)]
    n_ins = 0
    while work and n_ins < 40000:
        addr, D, rbp_D = work.pop()
        while fstart <= addr < fend and addr not in seen and n_ins < 40000:
            seen.add(addr)
            ins = next(pe.md.disasm(pe.read(addr, 16), addr, count=1), None)
            if ins is None:
                break
            n_ins += 1
            mnem, ops = ins.mnemonic, ins.op_str
            nxt = addr + ins.size
            frame_max = max(frame_max, D)
            # --- обновление кадра
            if mnem == "push":
                D += 8
                addr = nxt
                continue
            if mnem == "pop":
                D -= 8
                addr = nxt
                continue
            if mnem in ("sub", "add") and ops.startswith("rsp,"):
                try:
                    v = _imm(ops.split(",", 1)[1])
                    D += v if mnem == "sub" else -v
                except ValueError:
                    pass
                addr = nxt
                continue
            if mnem == "lea" and ops.startswith("rsp,"):
                m = re.search(r"\[rsp\s*([+-])\s*(0x[0-9a-fA-F]+|\d+)\]", ops)
                if m:
                    v = _imm(m.group(2))
                    D += v if m.group(1) == "+" else -v
                addr = nxt
                continue
            if mnem == "mov" and ops.replace(" ", "") == "rbp,rsp":
                rbp_D = D
                addr = nxt
                continue
            if mnem == "lea" and ops.startswith("rbp,"):
                m = re.search(r"\[rsp\s*([+-])\s*(0x[0-9a-fA-F]+|\d+)\]", ops)
                if m:
                    v = _imm(m.group(2))
                    rbp_D = D - (v if m.group(1) == "+" else -v)
                addr = nxt
                continue
            # --- управление потоком
            if mnem in ("ret", "int3", "ud2"):
                break
            if mnem == "jmp":
                try:
                    work.append((int(ops, 16), D, rbp_D))
                except ValueError:
                    pass
                break
            if mnem.startswith("j"):
                try:
                    work.append((int(ops, 16), D, rbp_D))
                except ValueError:
                    pass
                addr = nxt
                continue
            # --- чтения памяти в области входящих стековых аргументов
            if mnem != "lea":
                m = MEM_RE.search(ops)
                if m:
                    base, sign, disp = m.group(1), m.group(2), m.group(3)
                    off = _imm(disp) if disp else 0
                    if sign == "-":
                        off = -off
                    if base == "rsp":
                        rel = off - D
                    elif rbp_D is not None:
                        rel = off - rbp_D
                    else:
                        rel = None
                    if rel is not None and rel >= STACK_ARG0:
                        parts = [p.strip() for p in ops.split(",")]
                        mem_is_dst = (len(parts) == 2 and m.group(0) in parts[0] and mnem in STORE_MNEMS)
                        if not mem_is_dst:
                            k = 5 + (rel - STACK_ARG0) // 8
                            if k > max_k:
                                max_k = k
                            if len(ev) < 16:
                                ev.append({"at": f"0x{ins.address:x}", "rel": f"0x{rel:x}", "arg": k,
                                           "insn": f"{mnem} {ops}"})
            addr = nxt
    return {"est_args_by_callee": max_k if max_k >= 5 else None,
            "est_args_lower_bound": max(4, max_k),
            "frame_max_bytes": frame_max, "instructions": n_ins, "evidence": ev}


def _stack_slot(op_str: str):
    m = re.search(r"\[rsp \+ (0x[0-9a-fA-F]+)\]", op_str)
    if m:
        return int(m.group(1), 16)
    return None


def analyze_call_site(pe: PE, call_rva: int, dis_cache: dict) -> dict:
    fr = pe.func_range(call_rva)
    if fr is None:
        fstart, fend = max(0, call_rva - 0x400), call_rva + 5
    else:
        fstart, fend = fr
    if fstart not in dis_cache:
        dis_cache[fstart] = pe.disasm_func(fstart, fend)
    insns = dis_cache[fstart]
    idx = None
    for i, ins in enumerate(insns):
        if ins.address == call_rva:
            idx = i
            break
    if idx is None:
        start = max(fstart, call_rva - WIN_BYTES)
        o = pe.r2o(start)
        tmp = list(pe.md.disasm(pe.d[o:o + (call_rva + 5 - start)], start))
        if tmp and tmp[-1].address == call_rva:
            insns = tmp
            idx = len(tmp) - 1
        else:
            return {"call_rva": f"0x{call_rva:x}", "func": f"0x{fstart:x}",
                    "error": "call не найден при дизассемблировании"}
    slots: set[int] = set()
    regs: set[str] = set()
    lo = max(0, idx - WIN_INSNS)
    n = 0
    for ins in reversed(insns[lo:idx]):
        if n >= WIN_INSNS or call_rva - ins.address > WIN_BYTES:
            break
        mnem, ops = ins.mnemonic, ins.op_str
        # подготовка аргументов идёт ПОСЛЕ предыдущего вызова: на нём и останавливаемся
        if mnem in ("call", "jmp", "ret", "int3", "ud2") or mnem.startswith("j"):
            break
        n += 1
        if mnem in STORE_MNEMS or mnem in ("mov",):
            parts = [p.strip() for p in ops.split(",")]
            if len(parts) == 2:
                dst, src = parts
                off = _stack_slot(dst)
                if off is not None and off >= 0x20:
                    slots.add(off)
                if mnem == "mov" and src in REG_ALIASES and "[" not in dst:
                    regs.add(REG_ALIASES[src])
        elif mnem in ("lea", "xor"):
            parts = [p.strip() for p in ops.split(",")]
            if len(parts) == 2 and parts[0] in REG_ALIASES:
                if mnem == "lea" or parts[1] == parts[0]:
                    regs.add(REG_ALIASES[parts[0]])
    n_stack = ((max(slots) - 0x20) // 8 + 1) if slots else 0
    return {
        "call_rva": f"0x{call_rva:x}",
        "func": f"0x{fstart:x}",
        "regs": sorted(regs),
        "stack_slots": [f"0x{s:x}" for s in sorted(slots)],
        "call_site_stack_upper": 4 + n_stack if slots else None,
    }


def parse_hooks(path: Path) -> list[dict]:
    src = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"kRva\s*\[[^\]]*\]\s*=\s*\{([^}]*)\}", src)
    if not m:
        raise SystemExit(f"{path}: не найден массив kRva")
    rvas = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)ull", m.group(1))]
    nm = re.search(r"kName\s*\[[^\]]*\]\s*=\s*\{([^}]*)\}", src)
    names = re.findall(r'"([^"]+)"', nm.group(1)) if nm else []
    hooks = []
    for i, rva in enumerate(rvas):
        name = names[i] if i < len(names) else f"hook{i}"
        dm = re.search(r"detour%d\s*\(([^)]*)\)\s*\{" % i, src)
        declared = None
        if dm:
            declared = len([p for p in dm.group(1).split(",") if p.strip() and p.strip() != "void"])
        hooks.append({"idx": i, "name": name, "rva": rva, "declared_args": declared})
    return hooks


def check_rva(pe: PE, rva: int, declared: int | None = None) -> dict:
    callee = callee_stack_args(pe, rva)
    sites = pe.call_sites(rva)
    cache: dict = {}
    rows = [analyze_call_site(pe, c, cache) for c in sites]
    ups = [r["call_site_stack_upper"] for r in rows if r.get("call_site_stack_upper") is not None]
    hist: dict[str, int] = {}
    for r in rows:
        k = ",".join(r.get("stack_slots", [])) or "(нет)"
        hist[k] = hist.get(k, 0) + 1
    est = callee.get("est_args_by_callee")
    out = {
        "rva": f"0x{rva:x}",
        "call_sites": len(sites),
        "callee": callee,
        "est_args_by_callee": est,
        "call_sites_with_stack_stores": len(ups),
        "call_site_stack_upper_max": max(ups) if ups else None,
        "call_site_slot_sets": dict(sorted(hist.items(), key=lambda kv: -kv[1])[:12]),
        "sites": rows[:48],
        "sites_truncated": max(0, len(rows) - 48),
    }
    if declared is not None:
        out["declared_args"] = declared
        if est is not None:
            out["gate_ok"] = declared >= est
            out["gate_note"] = (f"тело функции читает входящий стековый аргумент #{est} → аргументов >= {est}; "
                                f"detour объявляет {declared}")
        else:
            out["gate_ok"] = declared >= 1
            out["gate_note"] = ("стековых аргументов в теле функции нет (<= 4 аргументов, регистры) → "
                                f"detour с {declared} арг. безопасен; call-site верхняя оценка "
                                f"{out['call_site_stack_upper_max']} (может быть локальными переменными)")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", type=Path, required=True)
    ap.add_argument("--rva", type=lambda s: int(s, 0), action="append", default=[])
    ap.add_argument("--hooks", type=Path, help="C-исходник хуков: kRva/kName и объявленная арность detourN")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    pe = PE(a.exe)
    targets: list[dict] = []
    if a.hooks:
        targets = parse_hooks(a.hooks)
    for r in a.rva:
        targets.append({"idx": None, "name": f"0x{r:x}", "rva": r, "declared_args": None})
    if not targets:
        raise SystemExit("нужен --rva и/или --hooks")

    report = {"schema": "arity-callsites/1", "session": 67, "exe": str(a.exe),
              "image_base": f"0x{pe.image_base:x}", "functions": []}
    all_ok = True
    for t in targets:
        res = check_rva(pe, t["rva"], t.get("declared_args"))
        res["name"] = t.get("name")
        if t.get("idx") is not None:
            res["idx"] = t["idx"]
        report["functions"].append(res)
        if res.get("gate_ok") is False:
            all_ok = False
        est = res["est_args_by_callee"]
        decl = res.get("declared_args")
        print(f"[{t.get('idx', '-')}] {t.get('name', ''):<20} 0x{t['rva']:<9x} call-site={res['call_sites']:<3d} "
              f"стек-арг(тело)={'<=4' if est is None else est:<3} "
              f"call-site верх={res['call_site_stack_upper_max'] or '-':<4} "
              f"declared={decl if decl is not None else '-':<4} "
              f"{'OK' if res.get('gate_ok', True) else 'FAIL: detour теряет аргументы'}")
    report["gate_ok"] = all_ok
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nJSON: {a.json}")
    print("ARITY BY CALL-SITE:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
