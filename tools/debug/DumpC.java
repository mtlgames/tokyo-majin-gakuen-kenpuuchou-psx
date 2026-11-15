// Headless: decompile every function to one C file (arg 0 = output path).
// Extra args (hex addresses): create functions there (callbacks analysis missed) and decompile only those.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class DumpC extends GhidraScript {
	@Override
	public void run() throws Exception {
		String[] args = getScriptArgs();
		List<Function> fs = new ArrayList<>();
		for (int i = 1; i < args.length; i++) {
			Function f = getFunctionAt(toAddr(args[i]));
			fs.add(f != null ? f : createFunction(toAddr(args[i]), null));
		}
		if (fs.isEmpty())
			currentProgram.getFunctionManager().getFunctions(true).forEach(fs::add);
		DecompInterface d = new DecompInterface();
		d.openProgram(currentProgram);
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			for (Function f : fs) {
				DecompileResults r = d.decompileFunction(f, 60, monitor);
				out.println("//== " + f.getEntryPoint() + " " + f.getName());
				out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed: " + r.getErrorMessage());
			}
		}
	}
}
