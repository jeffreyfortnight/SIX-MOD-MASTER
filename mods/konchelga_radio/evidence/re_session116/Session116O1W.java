import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;

import java.io.File;
import java.io.PrintWriter;
import java.util.LinkedHashSet;
import java.util.Set;

public class Session116O1W extends GhidraScript {
    private long base;
    private DecompInterface di;
    private PrintWriter w;
    private Set<Long> dumped = new LinkedHashSet<>();

    private void disasm(long rva) {
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (f == null) f = currentProgram.getFunctionManager().getFunctionContaining(toAddr(base + rva));
        if (f == null) return;
        w.println("===== DISASM 0x" + Long.toHexString(rva));
        InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (it.hasNext()) {
            Instruction ins = it.next();
            w.println("  " + ins.getAddress() + ": " + ins.toString());
        }
        w.flush();
    }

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
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1w.txt");
        w = new PrintWriter(out, "UTF-8");

        disasm(0x808120L);
        disasm(0x808190L);
        disasm(0x1733F00L);
        disasm(0x11B0BC0L);
        disasm(0x127320L);

        long[] rvas = {
            0x133AD10L, 0x133B050L, 0x133ACD0L,
            0x245E880L, 0x245DDB0L, 0x245E150L, 0x11B0A90L,
            0xF3D620L, 0xE7E0F0L
        };
        for (long r : rvas) dump(r, "target");

        w.close();
        println("DONE wrote " + out.getAbsolutePath());
    }
}
