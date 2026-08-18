import unittest
from src.runtime.execution_gate import ExecutionGate, ExecutionGateError, CapabilityStatus

class TestExecutionGate(unittest.TestCase):
    def test_run_doctor(self):
        gate = ExecutionGate()
        report = gate.run_doctor()
        self.assertIn("LLM", report)
        self.assertIn("Web search", report)
        self.assertIn("HTTP", report)
        self.assertIn("Browser", report)
        self.assertIn("GitHub", report)
        self.assertIn("Composio", report)
        self.assertIn("MCP", report)

    def test_capability_statuses(self):
        gate = ExecutionGate()
        status, details = gate.test_http()
        self.assertIn(status, [CapabilityStatus.CONNECTED, CapabilityStatus.FAILED])

    def test_enforce_live_gate(self):
        gate = ExecutionGate()
        try:
            gate.enforce_live_gate(strict=True)
        except ExecutionGateError as e:
            self.assertIn("LIVE Mode Execution Gate Failure", str(e))
