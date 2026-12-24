import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import java.io.File;
import java.io.PrintWriter;

public class DecompileV043f extends GhidraScript {
    @Override public void run() throws Exception {
        long base = currentProgram.getImageBase().getOffset();
        DecompInterface d = new DecompInterface();
        d.toggleCCode(true);
        d.openProgram(currentProgram);
        if (new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043f.txt").getParentFile() != null) new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043f.txt").getParentFile().mkdirs();
        PrintWriter out = new PrintWriter(new File("C:/unreal_project/SIX MOD MASTER/work/re/scripts/out/decomp_v043f.txt"), "UTF-8");
        FunctionManager fm = currentProgram.getFunctionManager();
        long[] rvas = {0x133b280L, 0x1cbb70L, 0x1cbc20L, 0x1cb910L, 0x4dd3390L, 0x4e66290L, 0x1cb420L, 0x1cb3e0L};
        for (long r : rvas) {
            Function f = fm.getFunctionContaining(toAddr(base + r));
            if (f == null) continue;
            out.printf("\n==================== RVA 0x%x ====================%n", f.getEntryPoint().getOffset() - base);
            DecompileResults res = d.decompileFunction(f, 60, monitor);
            if (res.decompileCompleted()) out.println(res.getDecompiledFunction().getC());
        }
        out.close();
        println("done f");
    }
}
