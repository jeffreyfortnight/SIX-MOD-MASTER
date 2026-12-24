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

public class DecompileV043 extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.toggleSyntaxTree(true);
        d.openProgram(currentProgram);
        String outPath = "C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043.txt";
        if (new File(outPath).getParentFile() != null) new File(outPath).getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File(outPath), "UTF-8");
        Set<Long> targets = new TreeSet<>();
        long[] seeds = {0x14D88E0L, 0x14D8AB0L, 0x1CB460L, 0x1CB250L, 0x1CB630L, 0x1CB9C0L, 0x93560L, 0x2433F00L};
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
        // Also scan instructions in 0x140000..0x180000 and 0x1b0000..0x1d5000 for operand scalar 0x3b8 / 0x3c0 / 0x124
        long[][] ranges = {{0x140000L, 0x160000L}, {0x1b0000L, 0x1d5000L}};
        InstructionIterator ii = currentProgram.getListing().getInstructions(toAddr(base + 0x140000), true);
        Set<Long> extra = new TreeSet<>();
        while (ii.hasNext()) {
            Instruction ins = ii.next();
            long rva = ins.getAddress().getOffset() - base;
            if (rva > 0x1d5000L) break;
            if (rva < 0x140000L || (rva >= 0x160000L && rva < 0x1b0000L)) continue;
            for (int opi = 0; opi < ins.getNumOperands(); opi++) {
                for (Object o : ins.getOpObjects(opi)) {
                    if (o instanceof Scalar) {
                        long val = ((Scalar) o).getUnsignedValue();
                        if (val == 0x3b8L || val == 0x3c0L || val == 0x124L) {
                            Function f = fm.getFunctionContaining(ins.getAddress());
                            if (f != null) extra.add(f.getEntryPoint().getOffset() - base);
                        }
                    }
                }
            }
        }
        println("extra funcs with 0x3b8/0x3c0/0x124: " + extra.size());
        Set<Long> all = new TreeSet<>();
        all.addAll(targets);
        all.addAll(extra);
        for (long rva : all) {
            Function f = fm.getFunctionContaining(toAddr(base + rva));
            out.printf("\n==================== RVA 0x%x (entry %s) ====================%n", rva, f != null ? f.getEntryPoint() : "null");
            if (f == null) continue;
            out.printf("// size=%d params=%d callers:/n", f.getBody().getNumAddresses(), f.getParameterCount());
            for (Reference ref : getReferencesTo(f.getEntryPoint())) {
                out.printf("//   from 0x%x (%s)\n", ref.getFromAddress().getOffset() - base, ref.getReferenceType());
            }
            DecompileResults res = d.decompileFunction(f, 60, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
            else out.println("DECOMPILE FAILED: " + res.getErrorMessage());
        }
        out.close();
        println("wrote " + outPath);
    }
}
