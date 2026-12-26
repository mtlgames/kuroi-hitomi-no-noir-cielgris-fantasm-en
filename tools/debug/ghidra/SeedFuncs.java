// Before analysis: set $gp and make a function at every jal target and every "addiu sp,sp,-N" after a jr ra.
// Arguments: code start, code end (hex).
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
import java.math.BigInteger;
import java.util.TreeSet;

public class SeedFuncs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        long lo = Long.parseLong(args[0], 16), hi = Long.parseLong(args[1], 16);
        Register gp = currentProgram.getRegister("gp");
        currentProgram.getProgramContext().setValue(gp, toAddr(lo), toAddr(hi - 1), BigInteger.valueOf(0x801294A4L));
        TreeSet<Long> entries = new TreeSet<>();
        for (long a = lo; a < hi; a += 4) {
            int w = getInt(toAddr(a));
            if ((w >>> 26) == 3) {
                long t = 0x80000000L | ((w & 0x3FFFFFFL) << 2);
                if (t >= lo && t < hi) entries.add(t);
            }
            if (w == 0x03E00008) {
                long n = a + 8;
                while (n < hi && getInt(toAddr(n)) == 0) n += 4;
                if (n < hi && (getInt(toAddr(n)) & 0xFFFF8000) == 0x27BD8000) entries.add(n);
            }
        }
        for (long e : entries) {
            disassemble(toAddr(e));
            createFunction(toAddr(e), null);
        }
        println("seeded " + entries.size());
    }
}
