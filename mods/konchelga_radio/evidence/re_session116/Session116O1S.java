import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;

import java.io.File;
import java.io.PrintWriter;
import java.util.LinkedHashSet;
import java.util.Set;

public class Session116O1S extends GhidraScript {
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
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1s.txt");
        w = new PrintWriter(out, "UTF-8");

        long[] rvas = {
            0x4380L, 0x4FD3FC0L, 0x4FD41B0L,
            0x2196E0L, 0x50E5900L, 0x50E57D0L, 0x219B80L, 0x219590L, 0x50E55F0L,
            0x245DCE0L, 0x1272F0L, 0x11B0BC0L, 0x127320L,
            0x51CC9A0L, 0x51CCA70L, 0x4EDDD10L, 0x74630L,
            0x245ABE0L, 0x807B80L
        };
        for (long r : rvas) dump(r, "target");

        w.close();
        println("DONE wrote " + out.getAbsolutePath() + " funcs=" + dumped.size());
    }
}
