import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.symbol.Reference;
import java.io.File;
import java.io.PrintWriter;
import java.util.Set;
import java.util.TreeSet;

public class DecompileV043d extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.openProgram(currentProgram);
        if (new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043d.txt").getParentFile() != null) new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043d.txt").getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043d.txt"), "UTF-8");
        FunctionManager fm = currentProgram.getFunctionManager();
        Set<Long> targets = new TreeSet<>();
        // vtable slot at 0xac6dbf8; find start of vtable (look for PTR_FUN_ pointers around it)
        long slotRva = 0xac6dbf8L;
        // print qwords around 0xac6dbf8
        for (long a = slotRva - 0x40; a <= slotRva + 0x20; a += 8) {
            long val = getLong(toAddr(base + a));
            out.printf("qword[0x%x] = 0x%x (rva 0x%x)%n", a, val, val - base);
        }
        // Find references to any address in [slotRva-0x200, slotRva] that could be vtable start
        for (long a = slotRva - 0x100; a <= slotRva; a += 8) {
            for (Reference ref : getReferencesTo(toAddr(base + a))) {
                Function f = fm.getFunctionContaining(ref.getFromAddress());
                out.printf("ref to vt cand 0x%x from 0x%x (func %s)%n", a, ref.getFromAddress().getOffset() - base, f != null ? "0x"+Long.toHexString(f.getEntryPoint().getOffset()-base) : "null");
                if (f != null && ref.getReferenceType().isData()) {
                    // not a code lea necessarily; only add if instruction is lea
                    if (getInstructionAt(ref.getFromAddress()).toString().startsWith("LEA")) {
                        targets.add(f.getEntryPoint().getOffset() - base);
                    }
                }
            }
        }
        // Also callers of 0x145103030 and FUN_1401cb450, and station methods around 0x1cbxxx that reference +0x128 or +0x124
        long[] rvas = {0x145103030L - 0x140000000L, 0x1cb450L, 0x1cb420L, 0x1cbb60L, 0x1cc0d0L, 0x1cc0c0L};
        for (long r : rvas) {
            Function f = fm.getFunctionContaining(toAddr(base + r));
            if (f != null) targets.add(f.getEntryPoint().getOffset() - base);
        }
        // Decompile all functions that reference [reg+0x128] or [reg+0x124] inside 0x1c0000..0x1e0000
        targets.add(0x1d83dd0L);
        for (long rva : targets) {
            Function f = fm.getFunctionContaining(toAddr(base + rva));
            if (f == null) continue;
            out.printf("\n==================== RVA 0x%x ====================%n", f.getEntryPoint().getOffset() - base);
            DecompileResults res = d.decompileFunction(f, 90, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
        }
        out.close();
        println("wrote decomp_v043d.txt targets=" + targets.size());
    }
}
