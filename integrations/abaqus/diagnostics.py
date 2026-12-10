"""Evidence-based failure categories; never change or automatically rerun a deck."""
import re

# Order preserves actionable input/environment errors ahead of generic termination.
RULES = (
    ("license", r"licen[cs]e.*(?:denied|failed|error|unavailable)|(?:unable|failed|cannot|could not).*?(?:checkout|check out|licen[cs]e)",
     "License checkout failed. Check the license service and solver entitlement, then submit a new run."),
    ("disk", r"no space left|disk (?:is )?full|insufficient disk space|not enough space on (?:the )?disk",
     "The solver reported insufficient disk space. Free space on the job and scratch drives before retrying."),
    ("distortion", r"excessive(?:ly)? distort|negative (?:element )?volume|zero (?:element )?volume",
     "The failed solve reported element distortion. Inspect the last converged frame, local mesh and prescribed travel; refine the affected region and review contact before preparing a new deck."),
    ("constraints", r"numerical singularity|zero pivot|overconstraint|over.constraint",
     "The failed solve reported a constraint or singularity problem. Review the identified node/DOF, disconnected material regions, mounting and competing boundary/contact constraints."),
    ("convergence", r"too many attempts made for this increment|time increment required is less|too many increments needed",
     "Abaqus exhausted increment convergence. Inspect the last converged frame and contact changes; review material data, mounting, mesh and stroke. A smaller initial increment alone may not resolve the cause."),
    ("terminated", r"process terminated by external request|SIGTERM|SIGINT",
     "The solver was interrupted externally. Check cancellation and process state before starting a separate run."),
)


def failure_message(text, exit_code):
    # A warning during a rejected trial is not the terminal cause. Report an
    # explicit cutback-limit error first, retaining distortion as contributing evidence.
    if re.search(r"\*{3}\s*ERROR:\s*(?:TOO MANY ATTEMPTS|TIME INCREMENT REQUIRED IS LESS|TOO MANY INCREMENTS)", text, re.I):
        advice = next(advice for code, _, advice in RULES if code == "convergence")
        extra = " Earlier iterations also reported element distortion." if re.search(r"excessive(?:ly)? distort", text, re.I) else ""
        return "[solver.convergence] " + advice + extra + " Evidence: increment convergence limit reached."
    for code, pattern, advice in RULES:
        match = re.search(pattern, text, re.I)
        if match:
            return f"[solver.{code}] {advice} Evidence: {match.group(0)[:240]}"
    error = re.search(r"\*{3}\s*(?:ERROR|FATAL)\s*:?([^\r\n]*)(?:\r?\n[ \t]{5,}([^*\r\n][^\r\n]*))?", text, re.I)
    if error:
        evidence = " ".join(part.strip() for part in error.groups() if part).strip()[:500]
        return "[solver.input_or_analysis] Abaqus reported an error. Correct the reported input or review the last converged state before retrying. Evidence: " + evidence
    if exit_code:
        return f"[solver.process] Abaqus launcher exited with code {exit_code}. Inspect solver.log and analysis.log for the process failure."
    return "[solver.incomplete] Missing Abaqus/Standard completion evidence in analysis.sta. Inspect diagnostics and process state; a partial ODB does not establish completion."
