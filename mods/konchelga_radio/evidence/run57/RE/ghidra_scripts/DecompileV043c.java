import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.symbol.Reference;
import java.io.File;
import java.io.PrintWriter;
import java.util.Set;
import java.util.TreeSet;

public class DecompileV043c extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.toggleSyntaxTree(true);
        d.openProgram(currentProgram);
        if (new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043c.txt").getParentFile() != null) new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043c.txt").getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043c.txt"), "UTF-8");
        FunctionManager fm = currentProgram.getFunctionManager();
        Set<Long> targets = new TreeSet<>();
        long[] rvas = {0x133ab80L, 0x14d8a40L, 0x133af30L, 0x1dff140L};
        for (long r : rvas) {
            Function f = fm.getFunctionContaining(toAddr(base + r));
            if (f != null) targets.add(f.getEntryPoint().getOffset() - base);
        }
        // xrefs to vtable slot address base + 0xac6dbf8 (data ref)
        Address vslot = toAddr(base + 0xac6dbf8L);
        for (Reference ref : getReferencesTo(vslot)) {
            Function f = fm.getFunctionContaining(ref.getFromAddress());
            out.printf("// vtable slot ref from 0x%x in %s%n", ref.getFromAddress().getOffset() - base, f != null ? f.getEntryPoint().toString() : "?");
            if (f != null) targets.add(f.getEntryPoint().getOffset() - base);
        }
        for (long rva : targets) {
            Function f = fm.getFunctionContaining(toAddr(base + rva));
            if (f == null) continue;
            out.printf("\n==================== RVA 0x%x ====================%n", f.getEntryPoint().getOffset() - base);
            DecompileResults res = d.decompileFunction(f, 90, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
        }
        out.close();
        println("wrote decomp_v043c.txt targets=" + targets.size());
    }
}
