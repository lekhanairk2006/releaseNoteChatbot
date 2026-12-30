import argparse
import csv
import json
import sys
import time
import urllib.request

BASE_URL = "http://localhost:8000"


def get_uploaded_filename():
    with urllib.request.urlopen(f"{BASE_URL}/api/files", timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    files = data.get("files", data) if isinstance(data, dict) else data
    if not files:
        sys.exit("No files found in /api/files. Upload your release note first.")
    first = files[0]
    if isinstance(first, dict):
        return first.get("filename") or first.get("name") or str(first)
    return str(first)


def ask_bot(question, filename, timeout=60):
    payload = json.dumps({"question": question, "filename": filename}).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/ask",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.perf_counter() - t0, 2)
    if isinstance(raw, dict):
        answer = (
            raw.get("answer")
            or raw.get("response")
            or raw.get("result")
            or raw.get("output")
            or json.dumps(raw)
        )
        chunks = raw.get("retrieved_chunks") or raw.get("sources") or raw.get("chunks") or ""
        if isinstance(chunks, (list, dict)):
            chunks = json.dumps(chunks)
    else:
        answer, chunks = str(raw), ""
    return answer, elapsed, chunks


def percentile(values, p):
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, int(round((p / 100.0) * (len(s) - 1))))
    return s[idx]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", required=True, help="e.g., 120b or 20b")
    parser.add_argument("--input", default="evals/roamly_golden_dataset_v2.csv")
    parser.add_argument("--filename", default="", help="Override uploaded filename")
    parser.add_argument("--sleep", type=float, default=0.5, help="Seconds between calls")
    args = parser.parse_args()

    filename = args.filename or get_uploaded_filename()
    out_path = f"evals/results_{args.variant}.csv"
    print(f"Running variant '{args.variant}' against '{filename}'...")

    with open(args.input, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    results = []
    latencies = []
    errors = 0

    for i, row in enumerate(rows, start=1):
        prompt = row["prompt"]
        try:
            answer, elapsed, chunks = ask_bot(prompt, filename)
            err = ""
            latencies.append(elapsed)
            status = f"{elapsed:.2f}s"
        except Exception as exc:
            answer, elapsed, chunks, err = "", "", "", str(exc)
            errors += 1
            status = f"ERROR: {exc}"

        print(f"[{i:02d}/{len(rows)}] {row['id']} ({row['severity']}) -> {status}")
        results.append({
            "id": row["id"],
            "category": row["category"],
            "severity": row["severity"],
            "scoring_type": row["scoring_type"],
            "prompt": prompt,
            "reference_answer": row["reference_answer"],
            "expected_behavior": row["expected_behavior"],
            "fail_condition": row["fail_condition"],
            "actual_answer": answer,
            "latency_s": elapsed,
            "retrieved_chunks": chunks,
            "error": err,
        })
        time.sleep(args.sleep)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSaved: {out_path}")
    print(f"Total: {len(results)} | Errors: {errors}")
    if latencies:
        print(
            f"Latency -> Avg: {sum(latencies)/len(latencies):.2f}s | "
            f"P50: {percentile(latencies, 50):.2f}s | "
            f"P95: {percentile(latencies, 95):.2f}s"
        )


if __name__ == "__main__":
    main()
