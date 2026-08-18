from src.runtime.execution_gate import ExecutionGate

gate = ExecutionGate()
report = gate.run_doctor()

lines = ["=== Doctor Capabilities Diagnostic Report ==="]
for name, info in report.items():
    status = info["status"].value
    req = "REQUIRED" if info["required"] else "OPTIONAL"
    details = info["details"]
    lines.append(f"• {name:12s} | [{status:14s}] | {req:8s} | {details}")

with open("doctor_output.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
