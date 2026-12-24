import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;

import java.io.File;
import java.io.PrintWriter;

public class Session116O1ZQ extends GhidraScript {
    private long base;
    private PrintWriter w;
    private DecompInterface di;

    private void disasmAll(long rva) {
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (f == null) { w.println("===== NOFUNC 0x" + Long.toHexString(rva)); return; }
        w.println("===== DISASM 0x" + Long.toHexString(rva) + " size=" + f.getBody().getNumAddresses());
        InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (it.hasNext()) {
            Instruction ins = it.next();
            w.println("  " + ins.getAddress() + ": " + ins.toString());
        }
        w.flush();
    }

    private void decomp(long rva) {
        Function g = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (g == null) { w.println("===== DECOMP NOFUNC 0x" + Long.toHexString(rva)); return; }
        DecompileResults res = di.decompileFunction(g, 30, monitor);
        w.println("===== DECOMP 0x" + Long.toHexString(rva));
        if (res.decompileCompleted()) w.println(res.getDecompiledFunction().getC());
        w.flush();
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        di = new DecompInterface();
        di.openProgram(currentProgram);
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1zq.txt");
        w = new PrintWriter(out, "UTF-8");
        disasmAll(0x1140BB0L);
        disasmAll(0xD6AEB0L);
        disasmAll(0x144DD3360L);
        disasmAll(0x144DD3390L);
        disasmAll(0x144E66290L);
        disasmAll(0x144E662D0L);
        decomp(0x144DD3390L);
        decomp(0x144E662D0L);
        decomp(0x144DD3360L);
        decomp(0x1140B50L);
        w.close();
        println("DONE");
    }
}
