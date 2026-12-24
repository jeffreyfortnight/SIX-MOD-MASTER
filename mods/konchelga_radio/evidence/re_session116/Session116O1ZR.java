import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

import java.io.File;
import java.io.PrintWriter;

public class Session116O1ZR extends GhidraScript {
    private long base;
    private PrintWriter w;

    private void rawRange(long rva, int maxIns) {
        w.println("===== RAW 0x" + Long.toHexString(rva));
        Address a = toAddr(base + rva);
        int n = 0;
        while (n < maxIns && a.getOffset() < base + rva + 0x600) {
            Instruction ins = currentProgram.getListing().getInstructionAt(a);
            if (ins == null) {
                disassemble(a);
                ins = currentProgram.getListing().getInstructionAt(a);
                if (ins == null) { w.println("  <no instr> at " + a); break; }
            }
            w.println("  " + ins.getAddress() + ": " + ins.toString());
            a = a.add(ins.getLength());
            n++;
            if (ins.getMnemonicString().equals("RET") && n > 2) break;
            if (ins.getMnemonicString().equals("INT3")) break;
        }
        w.flush();
    }

    @Override
    public void run() throws Exception {
        base = currentProgram.getImageBase().getOffset();
        File out = new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/s116_o1zr.txt");
        w = new PrintWriter(out, "UTF-8");
        rawRange(0x4E66290L, 60);
        rawRange(0x4E662D0L, 80);
        rawRange(0x4DD3360L, 80);
        rawRange(0x4DD3390L, 80);
        rawRange(0x5086550L, 40);
        rawRange(0x50864D0L, 40);
        w.close();
        println("DONE");
    }
}
