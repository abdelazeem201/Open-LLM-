"""Optional LLM step. Any model works: `command` reads a prompt on stdin and prints SPICE."""
import shlex, subprocess
from . import cmos

PROMPT = """Reduce the transistor count of this static CMOS cell.
Output = {function}
Inputs: {inputs}. Output pin: Y. Supplies: VDD VSS.
Rules: static CMOS only (no transmission gates). Use models {nmos} and {pmos}.
Current netlist ({count} transistors):
{spice}
{feedback}
Reply with MOSFET lines only: Mname drain gate source bulk model W= L=
"""

def improve(command, devs, inputs, tt, function, nmos, pmos, rounds=3, run=None):
    """Keep a proposal only if it passes the proof AND uses fewer transistors."""
    run = run or (lambda p: subprocess.run(shlex.split(command), input=p, capture_output=True,
                                           text=True, timeout=600, check=True).stdout)
    best, feedback, log = devs, "", []
    for _ in range(rounds):
        prompt = PROMPT.format(function=function, inputs=" ".join(inputs), nmos=nmos, pmos=pmos,
                               count=len(best), feedback=feedback,
                               spice=cmos.to_spice("cell", inputs, best, nmos, pmos))
        try:
            new = cmos.from_spice(run(prompt), nmos, pmos)
            error = cmos.prove(new, inputs, tt)
        except (ValueError, subprocess.SubprocessError, OSError) as e:
            new, error = None, str(e)
        if not error and len(new) >= len(best):
            error = "correct but not smaller"
        log.append(error or "accepted %d transistors" % len(new))
        if error:
            feedback = "Previous attempt rejected: " + error
        else:
            best, feedback = new, ""
    return best, log
