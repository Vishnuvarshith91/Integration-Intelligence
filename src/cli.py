import argparse
import sys
import json
from src.pipeline.runner import PipelineRunner
from src.storage.repository import DataRepository
from src.agents.analyst import AnalystAgent
from src.runtime.execution_gate import ExecutionGate, ExecutionGateError

def main():
    parser = argparse.ArgumentParser(description="Integration Intelligence CLI Engine")
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: doctor
    doc_parser = subparsers.add_parser("doctor", help="Run diagnostic checks on external capabilities")

    # Command: investigate
    inv_parser = subparsers.add_parser("investigate", help="Investigate a single app")
    inv_parser.add_argument("app", type=str, help="App name or slug (e.g. HubSpot)")

    # Command: research
    res_parser = subparsers.add_parser("research", help="Run batch research on apps registry")
    res_parser.add_argument("--input", type=str, default="apps/apps.yaml", help="Path to apps.yaml registry")
    res_parser.add_argument("--resume", action="store_true", help="Resume from previous state")

    # Command: verify
    ver_parser = subparsers.add_parser("verify", help="Run verification pass")

    # Command: analyze
    ana_parser = subparsers.add_parser("analyze", help="Perform pattern analysis")

    # Command: report
    rep_parser = subparsers.add_parser("report", help="Generate HTML case study report")
    rep_parser.add_argument("--output", type=str, default="reports/case-study.html", help="Output HTML file path")

    # Command: benchmark-fast
    fast_parser = subparsers.add_parser("benchmark-fast", help="Run fast deterministic 100-app benchmark without LLM")
    fast_parser.add_argument("--concurrency", type=int, default=20, help="HTTP fetch concurrency")

    args = parser.parse_args()
    gate = ExecutionGate()
    runner = PipelineRunner()
    repo = DataRepository()

    if args.command == "doctor":
        print("=== Integration Intelligence System Doctor ===\n")
        report = gate.run_doctor()
        print("Capabilities Diagnostic Report:\n")
        all_passed = True

        for name, info in report.items():
            status = info["status"]
            req_str = "REQUIRED" if info["required"] else "OPTIONAL"
            box = "[✓]" if status == "CONNECTED" else ("[!]" if status == "NOT CONFIGURED" else "[X]")
            print(f"{box} {name:<12}: {status.value:<15} ({req_str}) - {info['details']}")
            if info["required"] and status != "CONNECTED":
                all_passed = False

        print()
        if all_passed:
            print("[+] All REQUIRED capabilities CONNECTED! System is ready for LIVE execution.")
        else:
            print("[X] Some REQUIRED capabilities are NOT CONNECTED. LIVE execution will refuse to run until configured.")
            sys.exit(1)

    elif args.command == "investigate":
        print(f"=== Investigating App: {args.app} ===")
        try:
            gate.enforce_live_gate(strict=True)
        except ExecutionGateError as e:
            print(f"\n[X] {str(e)}")
            sys.exit(1)
            
        record = runner.run_single(args.app)
        print(json.dumps(record.model_dump(), indent=2))
        print(f"\n[+] Saved verified record to data/verified/{record.app_id}.json")

    elif args.command == "research":
        print("=== Running Batch Research Pipeline ===")
        try:
            gate.enforce_live_gate(strict=True)
        except ExecutionGateError as e:
            print(f"\n[X] {str(e)}")
            sys.exit(1)

        records = runner.run_batch(yaml_path=args.input, resume=args.resume)
        print(f"[+] Completed research batch for {len(records)} apps.")

    elif args.command == "verify":
        print("=== Verifying App Records ===")
        records = repo.load_all_verified()
        verifier = runner.verifier
        for r in records:
            res = verifier.verify(r)
            repo.save_app_verified(r)
        print(f"[+] Verified {len(records)} records.")

    elif args.command == "analyze":
        print("=== Pattern & Readiness Analysis ===")
        records = repo.load_all_verified()
        if not records:
            records = runner.run_batch(resume=True)
        analyst = AnalystAgent()
        results = analyst.analyze_dataset(records)
        print(json.dumps(results, indent=2))

    elif args.command == "report":
        print("=== Generating Interactive HTML Case Study ===")
        import os
        from src.models.app import AppResearch
        from src.report.html_generator import CaseStudyReportGenerator
        fast_path = os.path.join("data", "final", "fast_100.json")
        if os.path.exists(fast_path):
            print(f"[+] Loading 100 benchmark records from {fast_path}")
            with open(fast_path, "r", encoding="utf-8") as f:
                raw_records = json.load(f)
            records = [AppResearch(**r) for r in raw_records]
        else:
            records = repo.load_all_verified()
            if not records:
                print("[!] No verified dataset found. Running batch first...")
                records = runner.run_batch()
        generator = CaseStudyReportGenerator()
        out_path = generator.generate_report(records, output_path=args.output)
        print(f"[+] Successfully generated self-contained case study at: {out_path}")

    elif args.command == "benchmark-fast":
        print("=== Running Fast Deterministic 100-App Benchmark ===")
        from src.pipeline.fast_runner import FastBenchmarkRunner
        concurrency = getattr(args, "concurrency", 20)
        fast_runner = FastBenchmarkRunner(concurrency=concurrency)
        fast_runner.run_benchmark()

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
