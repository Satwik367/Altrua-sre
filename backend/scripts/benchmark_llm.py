"""Measure the AI layer: runbook search speed and LLM speed / accuracy.

Run from the backend folder, with Ollama running and the model pulled:

    python scripts/benchmark_llm.py            # one pass over the 10 test alerts
    python scripts/benchmark_llm.py --runs 3   # three passes (30 analyses)

It sends ten test alerts (one per runbook) through the same pipeline the app
uses (runbook search -> LLM -> safety check) and writes every result to
benchmark_results.csv. The numbers it prints are measured on YOUR machine;
copy them into the report.

"Expected action" is the action written in the matching runbook, so
"action matches runbook" shows how often the LLM agrees with the runbook.
"""

import argparse
import asyncio
import csv
import os
import statistics
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings  # noqa: E402
from app.models.alert import AlertIncident  # noqa: E402
from app.services.analysis import get_engine, rag_query  # noqa: E402

# (alert, severity, metrics, logs, expected runbook, expected action from that runbook)
CASES = [
    ("HighCPU", "warning", {"cpu_usage_percent": 97, "load_average_1m": 8.4}, ["worker process consuming 96% CPU", "request queue growing"], "high_cpu.md", "RESTART_SERVICE"),
    ("HighMemory", "warning", {"memory_usage_percent": 96}, ["OOM killer invoked for process worker", "memory usage rising steadily"], "high_memory.md", "RESTART_SERVICE"),
    ("DiskFull", "critical", {"disk_usage_percent": 98}, ["no space left on device", "write failed on /var/log"], "disk_full.md", "CLEAR_CACHE"),
    ("InstanceDown", "critical", {"up": 0}, ["health check timed out", "instance unreachable"], "server_down.md", "FAILOVER"),
    ("ServiceCrash", "critical", {"process_running": 0}, ["process exited unexpectedly with signal 9", "service entered failed state"], "service_crash.md", "RESTART_SERVICE"),
    ("HighLatency", "warning", {"p99_latency_ms": 2100}, ["upstream request timed out", "slow responses reported"], "high_latency.md", "SCALE_OUT"),
    ("Http5xxSpike", "critical", {"http_5xx_rate_percent": 14}, ["500 Internal Server Error rate increased", "errors started after deployment"], "http_5xx_spike.md", None),
    ("DatabaseDown", "critical", {"db_connections": 0}, ["connection refused by database", "database unavailable"], "database_failure.md", None),
    ("NetworkFailure", "critical", {"packet_loss_percent": 40}, ["connection timeout between nodes", "packet loss detected"], "network_failure.md", "INVESTIGATE"),
    ("AllHealthy", "info", {"cpu_usage_percent": 22, "memory_usage_percent": 41}, ["system normal", "no alerts firing"], "healthy_system.md", "NO_ACTION"),
]


def expected_action_from_runbook(runbooks_dir: str, filename: str):
    import re
    try:
        text = open(os.path.join(runbooks_dir, filename), encoding="utf-8").read()
    except OSError:
        return None
    found = re.search(r"\*\*Action\*\*:\s*([A-Z_]+)", text)
    return found.group(1) if found else None


async def main(runs: int) -> None:
    settings = get_settings()
    engine = get_engine()
    print(f"Model: {settings.ollama_model}   Ollama: {settings.ollama_host}   Mock mode: {settings.ollama_mock}")
    reachable = await engine.llm_client.check_health()
    if settings.ollama_mock:
        print("WARNING: OLLAMA_MOCK=true. Answers are canned, so LLM figures below are NOT model results.")
    elif not reachable:
        print("WARNING: Ollama is not reachable. Only the runbook search will be measured.")

    rows, rag_times = [], []
    for run in range(1, runs + 1):
        for alert, severity, metrics, logs, runbook, _ in CASES:
            expected = expected_action_from_runbook(engine.retriever.runbooks_dir, runbook)
            ctx = AlertIncident(alert_name=alert, severity=severity, service="worker-queue", instance="test-node-1", metrics=metrics, logs=logs)
            t0 = time.perf_counter()
            chunks = engine.retriever.get_relevant_context(rag_query(ctx), top_k=2)
            rag_ms = (time.perf_counter() - t0) * 1000
            rag_times.append(rag_ms)
            top = chunks[0].split("|")[0].replace("[Source:", "").strip() if chunks else ""

            t1 = time.perf_counter()
            result = await engine.analyze(ctx)
            total_ms = (time.perf_counter() - t1) * 1000
            source = engine.llm_client.last_source
            d = result.decision
            rows.append({
                "run": run, "alert": alert, "expected_runbook": runbook, "top_runbook": top, "runbook_correct": top == runbook,
                "rag_ms": round(rag_ms, 2), "source": source, "llm_ms": round(engine.llm_client.last_llm_ms, 1), "total_ms": round(total_ms, 1),
                "valid_json_decision": source == "llm", "action": d.action.value, "expected_action": expected or "",
                "action_matches_runbook": (d.action.value == expected) if expected else "", "confidence": d.confidence,
                "safety_approved": result.validation.approved, "safety_notes": " | ".join(result.validation.reasons)[:300],
            })
            print(f"  run {run} {alert:<15} runbook={'ok ' if top == runbook else 'MISS'} source={source:<8} action={d.action.value:<16} conf={d.confidence:<5} total={total_ms:8.0f} ms")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "benchmark_results.csv")
    with open(out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    n = len(rows)
    llm_rows = [r for r in rows if r["source"] == "llm"]
    print("\n================ SUMMARY ================")
    print(f"Analyses run:                       {n}")
    print(f"Correct runbook ranked first:       {sum(r['runbook_correct'] for r in rows)}/{n}")
    print(f"Runbook search time (median):       {statistics.median(rag_times):.2f} ms   (max {max(rag_times):.2f} ms)")
    if llm_rows:
        times = sorted(r["llm_ms"] for r in llm_rows)
        scored = [r for r in llm_rows if r["action_matches_runbook"] != ""]
        print(f"LLM answered with valid JSON:       {len(llm_rows)}/{n}")
        print(f"LLM response time (median):         {statistics.median(times) / 1000:.1f} s   (min {times[0] / 1000:.1f} s, max {times[-1] / 1000:.1f} s)")
        print(f"LLM action matches the runbook:     {sum(1 for r in scored if r['action_matches_runbook'])}/{len(scored)}")
        print(f"Average confidence:                 {statistics.mean(r['confidence'] for r in llm_rows):.2f}")
        print(f"Decisions passed the safety check:  {sum(r['safety_approved'] for r in llm_rows)}/{len(llm_rows)}")
    else:
        print("No real LLM answers were received, so there are no LLM figures to report.")
    print(f"Details written to {os.path.abspath(out)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    asyncio.run(main(parser.parse_args().runs))
