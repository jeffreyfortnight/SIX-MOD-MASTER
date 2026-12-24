import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.scalar.Scalar;
import ghidra.program.model.symbol.Reference;
import java.io.File;
import java.io.PrintWriter;
import java.util.HashSet;
import java.util.Set;
import java.util.TreeSet;

public class DecompileV043b extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.toggleSyntaxTree(true);
        d.openProgram(currentProgram);
        String outPath = "C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043b.txt";
        if (new File(outPath).getParentFile() != null) new File(outPath).getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File(outPath), "UTF-8");
        Set<Long> targets = new TreeSet<>();
        long[] seeds = {0x1984410L, 0x133ac30L, 0x14d89c0L, 0x4f22990L, 0x14d8c00L, 0x1cb250L, 0x1cb5a0L};
        FunctionManager fm = currentProgram.getFunctionManager();
        for (long rva : seeds) {
            targets.add(rva);
            Function f = fm.getFunctionContaining(toAddr(base + rva));
            if (f != null) {
                for (Reference ref : getReferencesTo(f.getEntryPoint())) {
                    Function caller = fm.getFunctionContaining(ref.getFromAddress());
                    if (caller != null) targets.add(caller.getEntryPoint().getOffset() - base);
                }
            }
        }
        // Find functions referencing both 0x360 and 0x3b8/0x3c0 anywhere in .text
        InstructionIterator ii = currentProgram.getListing().getInstructions(true);
        Set<Long> has360 = new HashSet<>();
        Set<Long> has3b8 = new HashSet<>();
        while (ii.hasNext()) {
            Instruction ins = ii.next();
            for (int opi = 0; opi < ins.getNumOperands(); opi++) {
                for (Object o : ins.getOpObjects(opi)) {
                    if (o instanceof Scalar) {
                        long val = ((Scalar) o).getUnsignedValue();
                        if (val == 0x360L || val == 0x3b8L || val == 0x3c0L) {
                            Function f = fm.getFunctionContaining(ins.getAddress());
                            if (f != null) {
                                long fr = f.getEntryPoint().getOffset() - base;
                                if (val == 0x360L) has360.add(fr); else has3b8.add(fr);
                            }
                        }
                    }
                }
            }
        }
        for (long fr : has3b8) if (has360.contains(fr)) targets.add(fr);
        println("has360=" + has360.size() + " has3b8=" + has3b8.size() + " both targets total=" + targets.size());
        for (long rva : targets) {
            Function f = fm.getFunctionContaining(toAddr(base + rva));
            out.printf("\n==================== RVA 0x%x (entry %s) ====================%n", rva, f != null ? f.getEntryPoint() : "null");
            if (f == null) continue;
            DecompileResults res = d.decompileFunction(f, 90, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
            else out.println("DECOMPILE FAILED: " + res.getErrorMessage());
        }
        out.close();
        println("wrote " + outPath);
    }
}
