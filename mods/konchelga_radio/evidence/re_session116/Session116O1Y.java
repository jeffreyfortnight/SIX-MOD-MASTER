import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

import java.io.File;
import java.io.PrintWriter;
import java.util.LinkedHashSet;
import java.util.Set;

public class Session116O1Y extends GhidraScript {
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
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1y.txt");
        w = new PrintWriter(out, "UTF-8");

        dump(0x133AC30L, "station_hist_ctor");
        // callers of 0x133AC30
        Set<Long> seen = new LinkedHashSet<>();
        ReferenceIterator it = currentProgram.getReferenceManager().getReferencesTo(toAddr(base + 0x133AC30L));
        while (it.hasNext()) {
            Reference ref = it.next();
            Function f = currentProgram.getFunctionManager().getFunctionContaining(ref.getFromAddress());
            if (f != null && seen.add(f.getEntryPoint().getOffset())) {
                w.println("CALLER OF 133AC30: 0x" + Long.toHexString(f.getEntryPoint().getOffset() - base));
                dumpFunc(f, "caller_of_133ac30");
            }
        }
        // Also decompile 0x1168860, 0x11688A0 (stream_pick prechecks) and 0x1CC330 (history related)
        dump(0x1168860L, "precheck1");
        dump(0x11688A0L, "precheck2");
        dump(0x1CC330L, "hist_1cc330");

        w.close();
        println("DONE wrote " + out.getAbsolutePath());
    }
}
