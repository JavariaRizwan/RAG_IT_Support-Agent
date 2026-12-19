"""Evaluate retrieval for every chunk setting (A, B, C) x mode (dense, keyword, hybrid).

Usage:
    python -m app.evaluation               # retrieval metrics for all 9 combinations
    python -m app.evaluation --answers     # also answer/abstention/citation metrics (uses the LLM)
Results go to reports/metrics.json, reports/retrieval_results.md and the README table.
"""
import argparse, json, os, re, time
from pathlib import Path

from app.config import CHUNK_CONFIGS

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "evaluation" / "evaluation_questions.json"
REPORT_DIR = ROOT / "reports"
README = ROOT / "README.md"
MODES = ["dense", "keyword", "hybrid"]


def _stem(name):
    """'account_mfa.pdf' and 'account_mfa.txt' are the same document."""
    return Path(name).stem if name else name


def retrieval_metrics(cases, mode, k=3):
    from app.retrieval import retrieve
    hit1 = hit3 = mrr = 0.0
    answerable = [c for c in cases if c["answerable"]]
    for case in answerable:
        docs = retrieve(case["question"], mode=mode, k=k, role="employee")
        found = [_stem(d.metadata.get("source")) for d in docs]
        relevant = {_stem(s) for s in case.get("supporting_sources", [])}
        ranks = [i for i, src in enumerate(found, 1) if src in relevant]
        if ranks:
            hit3 += 1
            hit1 += ranks[0] == 1
            mrr += 1.0 / ranks[0]
    n = max(1, len(answerable))
    return {"hit_at_1": round(hit1 / n, 3), "hit_at_3": round(hit3 / n, 3), "mrr_at_3": round(mrr / n, 3)}


def answer_metrics(cases, mode="hybrid"):
    from app.rag_pipeline import answer_question
    answer_ok = abstain_ok = citation_ok = 0
    latencies = []
    for c in cases:
        start = time.perf_counter()
        try:
            result = answer_question(c["question"], mode=mode, role="employee")
            latencies.append((time.perf_counter() - start) * 1000)
            text = result["answer"].lower()
            if c["answerable"]:
                keywords = [x.lower() for x in c.get("expected_keywords", [])]
                answer_ok += bool(keywords) and any(kw in text for kw in keywords)
            else:
                abstain_ok += "don't have enough information" in text
            valid = {x["label"] for x in result.get("retrieved_sources", [])}
            cited = {x["label"] for x in result.get("citations", [])}
            citation_ok += cited.issubset(valid)
        except Exception as exc:
            print("Evaluation case failed:", c["id"], exc)
        time.sleep(0.5)  # gentle on API rate limits
    answerable = max(1, sum(c["answerable"] for c in cases))
    unanswerable = max(1, sum(not c["answerable"] for c in cases))
    return {
        "answer_accuracy": round(answer_ok / answerable, 3),
        "abstention_accuracy": round(abstain_ok / unanswerable, 3),
        "citation_validity": round(citation_ok / max(1, len(cases)), 3),
        "average_latency_ms": round(sum(latencies) / max(1, len(latencies)), 1),
    }


def markdown_table(results):
    lines = ["| Chunk setting (size/overlap) | Mode | Hit@1 | Hit@3 | MRR@3 |", "|---|---|---|---|---|"]
    for cfg, (size, overlap) in CHUNK_CONFIGS.items():
        for mode in MODES:
            m = results["retrieval"][cfg][mode]
            lines.append(f"| {cfg} ({size}/{overlap}) | {mode} | {m['hit_at_1']:.3f} | {m['hit_at_3']:.3f} | {m['mrr_at_3']:.3f} |")
    return "\n".join(lines)


def update_readme(table):
    if not README.exists():
        return
    text = README.read_text(encoding="utf-8")
    new = re.sub(r"<!-- RESULTS_START -->.*?<!-- RESULTS_END -->",
                 lambda _: f"<!-- RESULTS_START -->\n{table}\n<!-- RESULTS_END -->", text, flags=re.S)
    README.write_text(new, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--answers", action="store_true", help="also run the LLM answer metrics")
    parser.add_argument("--answer-config", default=None, help="chunk setting for answer metrics (default: CHUNK_CONFIG)")
    args = parser.parse_args()

    cases = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    results = {"retrieval": {}, "k": 3, "n_answerable": sum(c["answerable"] for c in cases), "n_questions": len(cases)}
    for cfg in CHUNK_CONFIGS:
        os.environ["CHUNK_CONFIG"] = cfg  # point retrieval at this setting's index
        results["retrieval"][cfg] = {}
        for mode in MODES:
            results["retrieval"][cfg][mode] = retrieval_metrics(cases, mode)
            print(cfg, mode, results["retrieval"][cfg][mode])

    if args.answers:
        cfg = (args.answer_config or os.getenv("ANSWER_CONFIG") or "B").upper()
        os.environ["CHUNK_CONFIG"] = cfg
        results["answer_config"] = cfg
        results["answers"] = answer_metrics(cases, "hybrid")
        print(results["answers"])

    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    table = markdown_table(results)
    (REPORT_DIR / "retrieval_results.md").write_text(table + "\n", encoding="utf-8")
    update_readme(table)
    print("\n" + table)


if __name__ == "__main__":
    main()
