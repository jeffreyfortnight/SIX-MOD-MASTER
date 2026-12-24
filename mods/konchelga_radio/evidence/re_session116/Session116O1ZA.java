import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;

import java.io.File;
import java.io.PrintWriter;

public class Session116O1ZA extends GhidraScript {
    private long base;
    private PrintWriter w;
    private DecompInterface di;

    private void disasmAll(long rva) {
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + rva));
        if (f == null) return;
        w.println("===== DISASM 0x" + Long.toHexString(rva));
        InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (it.hasNext()) {
            Instruction ins = it.next();
            w.println("  " + ins.getAddress() + ": " + ins.toString());
        }
        w.flush();
    }

    private void disasmRange(long startRva, long endRva) {
        w.println("===== RANGE 0x" + Long.toHexString(startRva) + "..0x" + Long.toHexString(endRva));
        Address a = toAddr(base + startRva);
        while (a.getOffset() < base + endRva) {
            Instruction ins = currentProgram.getListing().getInstructionAt(a);
            if (ins == null) { a = a.add(1); continue; }
            w.println("  " + ins.getAddress() + ": " + ins.toString());
            a = a.add(ins.getLength());
        }
        w.flush();
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        di = new DecompInterface();
        di.openProgram(currentProgram);
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1za.txt");
        w = new PrintWriter(out, "UTF-8");
        disasmAll(0xD6AE60L);
        disasmAll(0xBB1340L);
        // find calls in 0x11B0BD0 to 0xd6ae60 and 0xbb1340
        Function f = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + 0x11B0BD0L));
        InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (it.hasNext()) {
            Instruction ins = it.next();
            if (ins.getMnemonicString().equals("CALL")) {
                String s = ins.toString();
                if (s.contains("d6ae60") || s.contains("bb1340") || s.contains("d6af90")) {
                    long off = ins.getAddress().getOffset() - base;
                    disasmRange(off - 0x30, off + 0x12);
                }
            }
        }
        // decompile 0x4FD4150 (calls state5_eval)
        Function g = currentProgram.getFunctionManager().getFunctionAt(toAddr(base + 0x4FD4150L));
        if (g != null) {
            DecompileResults res = di.decompileFunction(g, 30, monitor);
            if (res.decompileCompleted()) w.println("===== DECOMP 4FD4150\n" + res.getDecompiledFunction().getC());
        }
        w.close();
        println("DONE");
    }
}
