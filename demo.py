"""Repair a seeded match-3 balancing regression using a constrained coding worker."""
import argparse
import ast
import difflib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

SAMPLE = Path(__file__).resolve().parent
CORRECT = "required_wins = (attempts * target_percent + 99) // 100"
REGRESSION = "required_wins = attempts * target_percent // 100"
TICKET = ("Repair the Python assignment to required_wins. It must equal the minimum "
          "whole number of wins needed for at least target_percent of ALL attempts. "
          "Use integer arithmetic, including for very large attempt counts. "
          "Return only the assignment using attempts and target_percent. "
          "Allowed operators: +, -, *, // and parentheses. Do not use tools.")


def candidate_expression(response):
    text = response.strip()
    if text.startswith("```") and text.endswith("```"):
        text = "\n".join(text.splitlines()[1:-1]).strip()
    if len(text) > 250 or "\n" in text:
        raise ValueError("Expected one short assignment")
    body = ast.parse(text).body
    if len(body) != 1 or not isinstance(body[0], ast.Assign):
        raise ValueError("Expected an assignment")
    assignment = body[0]
    if len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name) or assignment.targets[0].id != "required_wins":
        raise ValueError("Only required_wins may change")
    nodes = list(ast.walk(assignment.value))
    allowed = (ast.Name, ast.Load, ast.Constant, ast.BinOp, ast.Add, ast.Sub,
               ast.Mult, ast.FloorDiv, ast.UnaryOp, ast.USub, ast.UAdd)
    if len(nodes) > 40 or any(not isinstance(n, allowed) for n in nodes):
        raise ValueError("Expected a small integer expression")
    for n in nodes:
        if isinstance(n, ast.Name) and n.id not in {"attempts", "target_percent"}:
            raise ValueError("Unexpected input name")
        if isinstance(n, ast.Constant) and (type(n.value) is not int or abs(n.value) > 1000):
            raise ValueError("Unexpected literal")
    return ast.unparse(assignment)


def evaluate(script):
    budget = runpy.run_path(str(script))["completion_budget"]
    for attempts in (48, 1, 2, 3, 5, 51, 100):
        for target in (80, 1, 25, 50, 99, 100):
            # Independent oracle: count finishes until the percentage threshold is met.
            needed = next(n for n in range(1, attempts + 1) if 100*n >= attempts*target)
            finishes = list(range(1, attempts + 1))
            for observed, expected in [(finishes, needed), (finishes[:needed-1], None)]:
                got = budget(attempts, observed, attempts, target)
                if got != expected:
                    raise ValueError(f"{attempts} attempts at {target}%: expected {expected}, got {got}")
    for target, expected in [(80, (13, None)), (100, (None, None))]:
        rows = json.loads((SAMPLE / "demo-results.json").read_text())["results"]
        actual = tuple(budget(r["attempts"], r["winningMoves"], r["moves"], target) for r in rows)
        if actual != expected:
            raise ValueError(f"Simulator replay at {target}%: expected {expected}, got {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Ask the signed-in Codex CLI for each edit")
    args = parser.parse_args()
    original = (SAMPLE / "move_budget.py").read_text()
    if original.count(CORRECT) != 1:
        parser.error("Expected the published example at commit 3fddab9")
    broken = original.replace(CORRECT, REGRESSION)
    print("Ticket:", TICKET, flush=True)
    with tempfile.TemporaryDirectory(prefix="match3-worker-") as folder:
        script = Path(folder) / "move_budget.py"
        feedback = "The current implementation rounds down: " + REGRESSION
        for attempt in range(1, 4):
            try:
                if args.live:
                    proc = subprocess.run(["codex", "exec", "--ephemeral", "--skip-git-repo-check",
                                           "--sandbox", "read-only", TICKET + "\n" + feedback],
                                          cwd=folder, capture_output=True, text=True, timeout=180)
                    if proc.returncode:
                        sys.exit("Codex failed: " + proc.stderr[-900:])
                    response = proc.stdout
                else:
                    response = [REGRESSION, CORRECT][attempt-1]
                line = candidate_expression(response)
                candidate = broken.replace(REGRESSION, line)
                script.write_text(candidate)
                print(f"Candidate {attempt}: {line}", flush=True)
                evaluate(script)
            except FileNotFoundError:
                parser.exit(2, "Live mode requires the Codex CLI on PATH. Install it and run codex login.\n")
            except subprocess.TimeoutExpired:
                parser.exit(2, "The live worker timed out after 180 seconds. Run the demo again.\n")
            except (ValueError, SyntaxError, ArithmeticError, IndexError) as err:
                feedback = f"Rejected candidate {response[:250]!r}. Validator: {err}"
                print(feedback, flush=True)
                if not args.live and attempt == 2:
                    return 1
                continue
            print("Accepted. Proposed patch against the seeded regression:")
            print("".join(difflib.unified_diff(broken.splitlines(True), candidate.splitlines(True),
                                               "before/move_budget.py", "after/move_budget.py")))
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
