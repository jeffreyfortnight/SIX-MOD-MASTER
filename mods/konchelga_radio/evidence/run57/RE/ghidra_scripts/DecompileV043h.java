import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import java.io.File;
import java.io.PrintWriter;

public class DecompileV043h extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.openProgram(currentProgram);
        if (new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043h.txt").getParentFile() != null) new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043h.txt").getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043h.txt"), "UTF-8");
        FunctionManager fm = currentProgram.getFunctionManager();
        long[] rvas = {
            0x25aba80L, 0x58bc4b0L, 0x5171b50L, 0x5171bd0L, 0x5171d60L, 0x5171d80L, 0x5171e80L,
            0x5171dd0L, 0x5171ca0L, 0x4dd34d0L, 0x4dd3460L, 0x5171df0L, 0x25ab8c0L
        };
        for (long r : rvas) {
            Function f = fm.getFunctionContaining(toAddr(base + r));
            if (f == null) { out.printf("NO FUNC at 0x%x%n", r); continue; }
            out.printf("\n==================== RVA 0x%x (entry 0x%x) ====================%n", r, f.getEntryPoint().getOffset() - base);
            DecompileResults res = d.decompileFunction(f, 90, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
            else out.println("DECOMPILE FAILED: " + res.getErrorMessage());
        }
        out.close();
        println("done h");
    }
}
