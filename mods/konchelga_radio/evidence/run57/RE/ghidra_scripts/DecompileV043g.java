import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import java.io.File;
import java.io.PrintWriter;

public class DecompileV043g extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.openProgram(currentProgram);
        if (new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043g.txt").getParentFile() != null) new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043g.txt").getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043g.txt"), "UTF-8");
        FunctionManager fm = currentProgram.getFunctionManager();
        long[] rvas = {
            0x45f6e0L, 0x43d3210L, 0x43d3670L, 0x528e070L, 0x528e0b0L,
            0x16bbbb0L, 0x16bb6c0L, 0x149e820L, 0x149e750L, 0x149e6e0L,
            0x4dd3330L, 0x4dd3390L, 0x4e66290L, 0x4e662d0L, 0x4ddb100L,
            0x5171ca0L, 0x5171d80L, 0x4ed6990L, 0x4ed7230L, 0x245ba80L,
            0x8404b0L, 0x20d8050L, 0x52fe270L, 0x4e66270L, 0x149e720L
        };
        for (long r : rvas) {
            Function f = fm.getFunctionContaining(toAddr(base + r));
            if (f == null) { out.printf("NO FUNC at 0x%x%n", r); continue; }
            out.printf("\n==================== RVA 0x%x (entry 0x%x) ====================%n", r, f.getEntryPoint().getOffset() - base);
            DecompileResults res = d.decompileFunction(f, 120, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
            else out.println("DECOMPILE FAILED: " + res.getErrorMessage());
        }
        out.close();
        println("done g");
    }
}
