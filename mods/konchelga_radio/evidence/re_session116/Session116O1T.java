import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;

import java.io.File;
import java.io.PrintWriter;
import java.util.LinkedHashSet;
import java.util.Set;

public class Session116O1T extends GhidraScript {
    private long base;
    private DecompInterface di;
    private PrintWriter w;
    private Set<Long> dumped = new LinkedHashSet<>();

    private void dumpFunc(Function f, String why) {
        if (f == null) return;
        long fe = f.getEntryPoint().getOffset() - base;
        if (!dumped.add(fe)) return;
        long sz = f.getBody().getNumAddresses();
        w.println("===== ENTRY 0x" + Long.toHexString(fe) + " size=" + sz + " why=" + why);
        if (sz > 25000) { w.println("(too big)"); w.flush(); return; }
        DecompileResults res = di.decompileFunction(f, 45, monitor);
        if (res.decompileCompleted()) w.println(res.getDecompiledFunction().getC());
        else w.println("DECOMP FAIL: " + res.getErrorMessage());
        w.println();
        w.flush();
    }

    private void dump(long rva, String why) {
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (f == null) f = currentProgram.getFunctionManager().getFunctionContaining(toAddr(base + rva));
        dumpFunc(f, why);
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        di = new DecompInterface();
        di.openProgram(currentProgram);
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1t.txt");
        w = new PrintWriter(out, "UTF-8");

        long[] rvas = {
            0x4FD3F20L, 0x14794A0L, 0x245F1D0L,
            0x11B0BD0L, 0x1140970L, 0x1140BB0L, 0x245F000L,
            0xD6AEB0L, 0xD6AE60L, 0xD6AF90L, 0xBB1390L, 0xBB1340L,
            0x133AF30L, 0x1CC3E0L, 0x11B0A90L
        };
        for (long r : rvas) dump(r, "target");

        w.close();
        println("DONE wrote " + out.getAbsolutePath() + " funcs=" + dumped.size());
    }
}
