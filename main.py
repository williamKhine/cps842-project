import json
import csv
import hashlib
import platform
from collections import Counter
from datetime import datetime, timezone
from itertools import product
from math import log1p, log2
from pathlib import Path
from statistics import mean


DATA_DIR = Path(__file__).resolve().parent / "data" / "CPS842_Prototype_Common_Data"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
SYSTEMS = ("S0", "S1", "S2")
TOLERANCE = 1e-12


def load_data(split: str = "development") -> tuple[list[dict], list[dict]]:
    """Load the PA3 query records and relevance judgments for one split."""
    if split not in ("development", "evaluation"):
        raise ValueError("split must be 'development' or 'evaluation'")

    with (DATA_DIR / f"{split}.jsonl").open(encoding="utf-8") as file:
        queries = [json.loads(line) for line in file if line.strip()]

    with (DATA_DIR / f"{split}_qrels.jsonl").open(encoding="utf-8") as file:
        judgments = [json.loads(line) for line in file if line.strip()]

    return queries, judgments


def proximity(body_hits):
    if len(body_hits) < 2 or any(not hits for hits in body_hits):
        return 0.0

    positions = sorted((position, term) for term, hits in enumerate(body_hits)
                       for position in hits)
    counts = Counter()
    left = 0
    shortest = positions[-1][0] - positions[0][0] + 1
    for position, term in positions:
        counts[term] += 1
        while len(counts) == len(body_hits):
            start, first_term = positions[left]
            shortest = min(shortest, position - start + 1)
            counts[first_term] -= 1
            if counts[first_term] == 0:
                del counts[first_term]
            left += 1
    return len(body_hits) / shortest


def candidate_features(terms, candidate):
    hits = candidate.get("body_hits") or {}
    body_hits = [set(hits.get(term) or ()) for term in terms]
    title_tokens = (candidate.get("title") or "").lower().split()
    title_counts = Counter(title_tokens)
    anchor_counts = Counter()
    for anchor in candidate.get("anchors") or ():
        count = anchor.get("count") or 0
        tokens = (anchor.get("text") or "").lower().split()
        for token, frequency in Counter(tokens).items():
            anchor_counts[token] += count * frequency

    body = sum(log1p(len(positions)) for positions in body_hits) / (
        (candidate.get("body_length") or 0) + 500
    )
    title = sum(log1p(title_counts[term]) for term in terms) / (len(title_tokens) + 10)
    anchor = sum(log1p(anchor_counts[term]) for term in terms) / (
        sum(anchor_counts.values()) + 10
    )
    return body, title, anchor, proximity(body_hits)


def prepare_split(split, manifest):
    for filename in (f"{split}.jsonl", f"{split}_qrels.jsonl"):
        digest = hashlib.sha256((DATA_DIR / filename).read_bytes()).hexdigest()
        if digest != manifest["files_sha256"][filename]:
            raise ValueError(f"Checksum mismatch for {filename}")

    queries, judgments = load_data(split)
    if len(queries) != 50:
        raise ValueError(f"Expected 50 {split} queries, got {len(queries)}")

    relevance = {(row["query_id"], row["doc_id"]): row["relevance"] for row in judgments}
    prepared = {}
    for query in queries:
        query_id = query["query_id"]
        terms = tuple(dict.fromkeys(query["query"].lower().split()))
        prepared[query_id] = [
            (doc["doc_id"], candidate_features(terms, doc), relevance[query_id, doc["doc_id"]])
            for doc in query["candidates"]
        ]
    return prepared


def dcg(labels):
    return sum((2 ** label - 1) / log2(rank + 1)
               for rank, label in enumerate(labels[:10], start=1))


def evaluate_query(candidates, system, wt=0, wa=0, proximity_weight=0):
    scores = []
    for doc_id, (body, title, anchor, closeness), relevance in candidates:
        score = body
        if system != "S0":
            score += wt * title + wa * anchor
        if system == "S2":
            score *= 1 + proximity_weight * closeness
        scores.append((doc_id, score, relevance))

    scores.sort(key=lambda row: (-row[1], row[0]))
    labels = [relevance for _, _, relevance in scores]
    ideal = dcg(sorted(labels, reverse=True))
    ndcg = dcg(labels) / ideal if ideal else 0.0
    mrr = next((1 / rank for rank, label in enumerate(labels[:10], start=1)
                if label >= 1), 0.0)
    return scores, ndcg, mrr


def development_trials(queries):
    def trial(system, wt, wa, proximity_weight=0):
        return mean(evaluate_query(docs, system, wt, wa, proximity_weight)[1]
                    for docs in queries.values())

    fields = [(wt, wa, trial("S1", wt, wa))
              for wt, wa in product((0.5, 1, 2), (0, 0.5, 1))]
    best_fields = max(row[-1] for row in fields)
    wt, wa, _ = next(row for row in fields if best_fields - row[-1] <= TOLERANCE)

    proximity_trials = [(weight, trial("S2", wt, wa, weight)) for weight in (0, 0.5, 1)]
    best_proximity = max(row[-1] for row in proximity_trials)
    weight, _ = next(row for row in proximity_trials if best_proximity - row[-1] <= TOLERANCE)

    rows = [("PA3", "S1", title, anchor, "", ndcg) for title, anchor, ndcg in fields]
    rows.extend(("PA3", "S2", wt, wa, weight_trial, ndcg)
                for weight_trial, ndcg in proximity_trials)
    return (wt, wa, weight), rows


def write_csv(filename, header, rows):
    with (RESULTS_DIR / filename).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header.split(","))
        writer.writerows(rows)


def write_json(filename, data):
    (RESULTS_DIR / filename).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    development = prepare_split("development", manifest)
    parameters, trials = development_trials(development)
    wt, wa, weight = parameters
    write_csv("development_trials.csv", "dataset,system,wt,wa,lambda,mean_ndcg_at_10", trials)
    write_json("manifest.json", {"dataset": "PA3", **manifest})
    write_json("config.json", {
        "dataset": "PA3",
        "source_manifest": "manifest.json",
        "development_query_count": len(development),
        "evaluation_query_count": manifest["evaluation"]["queries"],
        "wt": wt,
        "wa": wa,
        "lambda": weight,
        "freeze_timestamp": datetime.now(timezone.utc).isoformat(),
        "software_versions": {"python": platform.python_version()},
        "corrections": [],
    })
    evaluation = prepare_split("evaluation", manifest)

    rankings = []
    per_query = []
    evaluation_metrics = {system: {} for system in SYSTEMS}
    for split, queries in (("development", development), ("evaluation", evaluation)):
        for query_id, docs in queries.items():
            for system in SYSTEMS:
                scored, ndcg, mrr = evaluate_query(docs, system, *parameters)
                prefix = ("PA3", split, query_id, system)
                rankings.extend((*prefix, rank, doc_id, score)
                                for rank, (doc_id, score, _) in enumerate(scored, start=1))
                per_query.append((*prefix, ndcg, mrr))
                if split == "evaluation":
                    evaluation_metrics[system][query_id] = (ndcg, mrr)

    summary = []
    for system, metrics in evaluation_metrics.items():
        ndcgs, mrrs = zip(*metrics.values())
        summary.append(("PA3", system, len(metrics), mean(ndcgs), mean(mrrs)))

    comparisons = []
    for higher, lower in (("S1", "S0"), ("S2", "S1")):
        differences = [evaluation_metrics[higher][query_id][0] -
                       evaluation_metrics[lower][query_id][0] for query_id in evaluation]
        wins = sum(delta > TOLERANCE for delta in differences)
        losses = sum(delta < -TOLERANCE for delta in differences)
        comparisons.append(("PA3", f"{higher}-{lower}", wins, len(differences) - wins - losses, losses))

    write_csv("rankings.csv", "dataset,split,query_id,system,rank,doc_id,score", rankings)
    write_csv("per_query.csv", "dataset,split,query_id,system,ndcg_at_10,mrr_at_10", per_query)
    write_csv("summary.csv", "dataset,system,evaluation_query_count,mean_ndcg_at_10,mean_mrr_at_10", summary)
    write_csv("comparisons.csv", "dataset,comparison,wins,ties,losses", comparisons)
    for _, system, _, ndcg, mrr in summary:
        print(f"{system}  nDCG@10 {ndcg:.4f}  MRR@10 {mrr:.4f}")


if __name__ == "__main__":
    main()
