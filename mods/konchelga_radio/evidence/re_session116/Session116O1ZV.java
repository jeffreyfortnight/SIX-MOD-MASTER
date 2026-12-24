import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;

import java.io.File;
import java.io.PrintWriter;

public class Session116O1ZV extends GhidraScript {
    private long base;
    private PrintWriter w;
    private DecompInterface di;

    private void decomp(long rva) {
        Function g = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (g == null) g = currentProgram.getFunctionManager().getFunctionContaining(toAddr(base + rva));
        if (g == null) { w.println("===== NOFUNC 0x" + Long.toHexString(rva)); return; }
        DecompileResults res = di.decompileFunction(g, 60, monitor);
        w.println("===== DECOMP 0x" + Long.toHexString(rva) + " entry=0x" + Long.toHexString(g.getEntryPoint().getOffset() - base));
        if (res.decompileCompleted()) w.println(res.getDecompiledFunction().getC());
        w.flush();
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        di = new DecompInterface();
        di.openProgram(currentProgram);
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1zv.txt");
        w = new PrintWriter(out, "UTF-8");
        decomp(0x245E260L);
        decomp(0x245E300L);
        decomp(0x245E350L);
        decomp(0x245E480L);
        decomp(0x245E690L);
        decomp(0x12DEB60L);
        w.close();
        println("DONE");
    }
}
