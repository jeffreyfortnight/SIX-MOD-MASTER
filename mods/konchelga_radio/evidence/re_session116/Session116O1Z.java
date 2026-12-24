import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

import java.io.File;
import java.io.PrintWriter;

public class Session116O1Z extends GhidraScript {
    private long base;
    private PrintWriter w;

    private void disasm(long rva) {
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (f == null) f = currentProgram.getFunctionManager().getFunctionContaining(toAddr(base + rva));
        if (f == null) { w.println("NO FUNC at " + Long.toHexString(rva)); return; }
        w.println("===== DISASM 0x" + Long.toHexString(f.getEntryPoint().getOffset() - base));
        InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (it.hasNext()) {
            Instruction ins = it.next();
            w.println("  " + ins.getAddress() + ": " + ins.toString());
        }
        w.flush();
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1z.txt");
        w = new PrintWriter(out, "UTF-8");
        disasm(0x1140970L);
        disasm(0x245F000L);
        disasm(0x784570L);
        disasm(0xD6AF90L);
        // callers of 0x1140970
        ReferenceIterator it = currentProgram.getReferenceManager().getReferencesTo(toAddr(base + 0x1140970L));
        while (it.hasNext()) {
            Reference ref = it.next();
            Function f = currentProgram.getFunctionManager().getFunctionContaining(ref.getFromAddress());
            w.println("REF to 1140970 from " + (f != null ? "0x" + Long.toHexString(f.getEntryPoint().getOffset() - base) : "DATA") + " at 0x" + Long.toHexString(ref.getFromAddress().getOffset() - base));
        }
        w.close();
        println("DONE");
    }
}
