"""CPS842 Prototype Project — PA3 Candidate Ranking System (S0, S1, S2).

Usage:
    python3 main.py            Run dev tuning, freeze weights, and evaluate all 50 queries
    python3 main.py E015       Show S0/S1/S2 rankings and scores for one query
    python3 main.py E015 1     Also trace B, T, A, proximity C, and scores for rank #1 (in S2)
"""

import csv
import hashlib
import json
import platform
import sys
from collections import Counter
from datetime import datetime, timezone
from itertools import product
from math import log1p, log2
from pathlib import Path
from statistics import mean


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "CPS842_Prototype_Common_Data"
EVAL_DIR = BASE_DIR / "evaluation"
SYSTEMS = ("S0", "S1", "S2")
TOLERANCE = 1e-12


def load_data(split="development"):
    """Load PA3 query records and relevance labels for one split."""
    if split not in ("development", "evaluation"):
        raise ValueError("split must be 'development' or 'evaluation'")

    with (DATA_DIR / f"{split}.jsonl").open(encoding="utf-8") as file:
        queries = [json.loads(line) for line in file if line.strip()]

    with (DATA_DIR / f"{split}_qrels.jsonl").open(encoding="utf-8") as file:
        judgments = [json.loads(line) for line in file if line.strip()]

    return queries, judgments


def shortest_window(body_hits):
    """Find the shortest body span covering every query term.

    Returns (C, span, start_pos, end_pos), or (0.0, None, None, None) when there
    are fewer than 2 distinct query terms or any term has no body hits.
    """
    if len(body_hits) < 2 or any(not hits for hits in body_hits):
        return 0.0, None, None, None

    positions = sorted(
        (pos, term_i)
        for term_i, hits in enumerate(body_hits)
        for pos in hits
    )
    counts = Counter()
    left = 0
    best_span = None
    best_range = (None, None)

    for pos, term_i in positions:
        counts[term_i] += 1
        while len(counts) == len(body_hits):
            start, first_term = positions[left]
            span = pos - start + 1
            if best_span is None or span < best_span:
                best_span = span
                best_range = (start, pos)
            counts[first_term] -= 1
            if counts[first_term] == 0:
                del counts[first_term]
            left += 1

    return len(body_hits) / best_span, best_span, best_range[0], best_range[1]


def proximity(body_hits):
    """Return proximity score C = |Q| / W (or 0.0 when undefined)."""
    return shortest_window(body_hits)[0]


def candidate_features(terms, candidate):
    """Compute (B, T, A, C) for one candidate document."""
    hits = candidate.get("body_hits") or {}
    body_hits = [set(hits.get(term) or ()) for term in terms]

    title_tokens = (candidate.get("title") or "").lower().split()
    title_counts = Counter(title_tokens)

    anchor_counts = Counter()
    for anchor in candidate.get("anchors") or ():
        count = anchor.get("count") or 0
        tokens = (anchor.get("text") or "").lower().split()
        for token, freq in Counter(tokens).items():
            anchor_counts[token] += count * freq

    body = sum(log1p(len(pos)) for pos in body_hits) / (
        (candidate.get("body_length") or 0) + 500
    )
    title = sum(log1p(title_counts[t]) for t in terms) / (len(title_tokens) + 10)
    anchor = sum(log1p(anchor_counts[t]) for t in terms) / (
        sum(anchor_counts.values()) + 10
    )
    return body, title, anchor, proximity(body_hits)


def prepare_split(split, manifest):
    """Verify file checksums, load one split, and extract candidate features."""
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
        qid = query["query_id"]
        terms = tuple(dict.fromkeys(query["query"].lower().split()))
        prepared[qid] = [
            (doc["doc_id"], candidate_features(terms, doc), relevance[qid, doc["doc_id"]])
            for doc in query["candidates"]
        ]
    return prepared


def dcg(labels):
    """Compute DCG@10 using gain = 2^r - 1 and discount = log2(rank + 1)."""
    return sum(
        (2 ** label - 1) / log2(rank + 1)
        for rank, label in enumerate(labels[:10], start=1)
    )


def score_and_rank(scored_rows):
    """Sort (doc_id, score, relevance) rows and compute nDCG@10 and MRR@10."""
    # Highest unrounded score first; break ties by doc_id in Unicode order.
    ranked = sorted(scored_rows, key=lambda row: (-row[1], row[0]))
    labels = [rel for _, _, rel in ranked]
    ideal = dcg(sorted(labels, reverse=True))
    ndcg = dcg(labels) / ideal if ideal else 0.0
    mrr = next(
        (1 / rank for rank, label in enumerate(labels[:10], start=1) if label >= 1),
        0.0,
    )
    return ranked, ndcg, mrr


def evaluate_query(candidates, system, wt=0, wa=0, proximity_weight=0):
    """Score and rank all candidates for one query under S0, S1, or S2."""
    rows = []
    for doc_id, (body, title, anchor, closeness), relevance in candidates:
        score = body
        if system != "S0":
            score += wt * title + wa * anchor
        if system == "S2":
            score *= 1 + proximity_weight * closeness
        rows.append((doc_id, score, relevance))
    return score_and_rank(rows)


def development_trials(queries):
    """Select S1 weights (9 trials) and S2 lambda (3 trials) on development only."""
    def mean_ndcg(system, wt, wa, proximity_weight=0):
        return mean(
            evaluate_query(docs, system, wt, wa, proximity_weight)[1]
            for docs in queries.values()
        )

    # Product order tries smaller wt, then smaller wa first (matches tie rule).
    fields = [
        (wt, wa, mean_ndcg("S1", wt, wa))
        for wt, wa in product((0.5, 1, 2), (0, 0.5, 1))
    ]
    best_fields = max(row[-1] for row in fields)
    wt, wa, _ = next(row for row in fields if best_fields - row[-1] <= TOLERANCE)

    # Keep chosen S1 weights fixed while trying lambda in {0, 0.5, 1}.
    prox_trials = [
        (lam, mean_ndcg("S2", wt, wa, lam))
        for lam in (0, 0.5, 1)
    ]
    best_prox = max(row[-1] for row in prox_trials)
    lam, _ = next(row for row in prox_trials if best_prox - row[-1] <= TOLERANCE)

    rows = [("PA3", "S1", t_w, a_w, "", ndcg) for t_w, a_w, ndcg in fields]
    rows.extend(("PA3", "S2", wt, wa, lam_val, ndcg) for lam_val, ndcg in prox_trials)
    return (wt, wa, lam), rows


def write_csv(folder, filename, header, rows):
    with (folder / filename).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)


def write_json(folder, filename, data):
    (folder / filename).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def run_evaluation():
    """Run dev tuning, save frozen config, then evaluate all 50 evaluation queries."""
    EVAL_DIR.mkdir(exist_ok=True)
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))

    # Tune and freeze weights using development queries before opening evaluation labels.
    development = prepare_split("development", manifest)
    parameters, trials = development_trials(development)
    wt, wa, lam = parameters

    write_csv(EVAL_DIR, "development_trials.csv", "dataset,system,wt,wa,lambda,mean_ndcg_at_10", trials)
    write_json(EVAL_DIR, "manifest.json", {"dataset": "PA3", **manifest})
    write_json(EVAL_DIR, "config.json", {
        "dataset": "PA3",
        "source_manifest": "manifest.json",
        "development_query_count": len(development),
        "evaluation_query_count": manifest["evaluation"]["queries"],
        "wt": wt,
        "wa": wa,
        "lambda": lam,
        "freeze_timestamp": datetime.now(timezone.utc).isoformat(),
        "software_versions": {"python": platform.python_version()},
        "corrections": [
            "Moved output folder from results/ to evaluation/ to match the Prototype submission guide; chosen parameters and metrics did not change."
        ],
    })

    evaluation = prepare_split("evaluation", manifest)

    rankings = []
    per_query = []
    eval_metrics = {system: {} for system in SYSTEMS}
    for split, queries in (("development", development), ("evaluation", evaluation)):
        for qid, docs in queries.items():
            for system in SYSTEMS:
                scored, ndcg, mrr = evaluate_query(docs, system, wt, wa, lam)
                prefix = ("PA3", split, qid, system)
                rankings.extend(
                    (*prefix, rank, doc_id, score)
                    for rank, (doc_id, score, _) in enumerate(scored, start=1)
                )
                per_query.append((*prefix, ndcg, mrr))
                if split == "evaluation":
                    eval_metrics[system][qid] = (ndcg, mrr)

    summary = []
    for system in SYSTEMS:
        ndcgs, mrrs = zip(*eval_metrics[system].values())
        summary.append(("PA3", system, len(ndcgs), mean(ndcgs), mean(mrrs)))

    comparisons = []
    for higher, lower in (("S1", "S0"), ("S2", "S1")):
        diffs = [eval_metrics[higher][q][0] - eval_metrics[lower][q][0] for q in evaluation]
        wins = sum(d > TOLERANCE for d in diffs)
        losses = sum(d < -TOLERANCE for d in diffs)
        comparisons.append(("PA3", f"{higher}-{lower}", wins, len(diffs) - wins - losses, losses))

    write_csv(EVAL_DIR, "rankings.csv", "dataset,split,query_id,system,rank,doc_id,score", rankings)
    write_csv(EVAL_DIR, "per_query.csv", "dataset,split,query_id,system,ndcg_at_10,mrr_at_10", per_query)
    write_csv(EVAL_DIR, "summary.csv", "dataset,system,evaluation_query_count,mean_ndcg_at_10,mean_mrr_at_10", summary)
    write_csv(EVAL_DIR, "comparisons.csv", "dataset,comparison,wins,ties,losses", comparisons)

    print(f"Frozen parameters: wt={wt}, wa={wa}, lambda={lam}")
    print("\nEvaluation Results (50 queries):")
    for _, system, _, ndcg, mrr in summary:
        print(f"  {system}  nDCG@10={ndcg:.4f}  MRR@10={mrr:.4f}")
    print("\nWin / Tie / Loss (nDCG@10):")
    for _, comp, wins, ties, losses in comparisons:
        print(f"  {comp}  wins={wins}  ties={ties}  losses={losses}")


def load_parameters():
    """Load frozen weights from evaluation/config.json (or tune on dev if missing)."""
    config_path = EVAL_DIR / "config.json"
    if config_path.exists():
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        return cfg["wt"], cfg["wa"], cfg["lambda"]
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    params, _ = development_trials(prepare_split("development", manifest))
    return params


def trace_candidate(terms, doc, relevance, wt, wa, lam):
    """Print step-by-step B, T, A, proximity window C, and S0/S1/S2 scores."""
    hits = doc.get("body_hits") or {}
    body_hits = [set(hits.get(t) or ()) for t in terms]
    body_len = doc.get("body_length") or 0
    title_tokens = (doc.get("title") or "").lower().split()
    title_counts = Counter(title_tokens)

    anchor_counts = Counter()
    for anchor in doc.get("anchors") or ():
        count = anchor.get("count") or 0
        for token, freq in Counter((anchor.get("text") or "").lower().split()).items():
            anchor_counts[token] += count * freq
    anchor_len = sum(anchor_counts.values())

    body, title, anchor, closeness = candidate_features(terms, doc)
    _, span, start, end = shortest_window(body_hits)

    print("\n--- Candidate Calculation Trace ---")
    print(f"URL:       {doc['doc_id']}")
    print(f"Title:     {doc.get('title')!r}")
    print(f"Relevance: {relevance:g}")

    print(f"\nBody (L_body={body_len}):")
    for term, pos in zip(terms, body_hits):
        print(f"  {term!r}: {len(pos)} distinct hits, ln(1+tf)={log1p(len(pos)):.4f}, positions={sorted(pos)[:8]}")
    print(f"  B = {body:.6f}")

    print(f"\nTitle (L_title={len(title_tokens)}): {title_tokens}")
    for term in terms:
        print(f"  {term!r}: tf={title_counts[term]}, ln(1+tf)={log1p(title_counts[term]):.4f}")
    print(f"  T = {title:.6f}")

    print(f"\nAnchors (L_anchor={anchor_len}):")
    for term in terms:
        print(f"  {term!r}: weighted tf={anchor_counts[term]}, ln(1+tf)={log1p(anchor_counts[term]):.4f}")
    print(f"  A = {anchor:.6f}")

    print("\nProximity:")
    if span is None:
        print("  C = 0.0 (needs >= 2 query terms with body hits for every term)")
    else:
        print(f"  Shortest covering window = [{start}, {end}], span W = {end} - {start} + 1 = {span}")
        print(f"  C = {len(terms)} / {span} = {closeness:.6f}")

    s0 = body
    s1 = body + wt * title + wa * anchor
    s2 = s1 * (1 + lam * closeness)
    print(f"\nScores (wt={wt}, wa={wa}, lambda={lam}):")
    print(f"  S0 = {s0:.6f}")
    print(f"  S1 = {body:.6f} + {wt}*{title:.6f} + {wa}*{anchor:.6f} = {s1:.6f}")
    print(f"  S2 = {s1:.6f} * (1 + {lam}*{closeness:.6f}) = {s2:.6f}")


def show_query(query_id, trace_rank=None):
    """Display S0/S1/S2 rankings for one query and optionally trace one rank."""
    qid = query_id.upper()
    split = "development" if qid.startswith("D") else "evaluation"
    queries, judgments = load_data(split)
    query = next((q for q in queries if q["query_id"] == qid), None)
    if query is None:
        raise SystemExit(f"Query {qid!r} not found in {split} split.")

    wt, wa, lam = load_parameters()
    terms = tuple(dict.fromkeys(query["query"].lower().split()))
    relevance = {r["doc_id"]: r["relevance"] for r in judgments if r["query_id"] == qid}
    docs = [
        (doc["doc_id"], candidate_features(terms, doc), relevance[doc["doc_id"]])
        for doc in query["candidates"]
    ]
    raw_by_id = {doc["doc_id"]: doc for doc in query["candidates"]}
    feat_by_id = {doc_id: feats for doc_id, feats, _ in docs}

    results = {sys_name: evaluate_query(docs, sys_name, wt, wa, lam) for sys_name in SYSTEMS}
    ranks = {
        sys_name: {doc_id: i for i, (doc_id, _, _) in enumerate(results[sys_name][0], start=1)}
        for sys_name in SYSTEMS
    }
    scores = {
        sys_name: {doc_id: sc for doc_id, sc, _ in results[sys_name][0]}
        for sys_name in SYSTEMS
    }

    print(f"Query {qid} ({split}): {query['query']!r}  |  Q = {list(terms)}")
    print(f"Weights: wt={wt}, wa={wa}, lambda={lam}")
    for sys_name in SYSTEMS:
        _, ndcg, mrr = results[sys_name]
        print(f"  {sys_name}: nDCG@10={ndcg:.4f}  MRR@10={mrr:.4f}")

    print("\nRanked by S2:")
    print(f"{'S0':>2} {'S1':>2} {'S2':>2} {'Rel':>4}  {'S0_sc':>8} {'S1_sc':>8} {'S2_sc':>8}  {'B':>7} {'T':>7} {'C':>6}  URL")
    print("-" * 92)
    s2_list = results["S2"][0]
    for doc_id, _, rel in s2_list:
        b, t, _, c = feat_by_id[doc_id]
        print(
            f"{ranks['S0'][doc_id]:>2} {ranks['S1'][doc_id]:>2} {ranks['S2'][doc_id]:>2} {rel:>4g}  "
            f"{scores['S0'][doc_id]:>8.5f} {scores['S1'][doc_id]:>8.5f} {scores['S2'][doc_id]:>8.5f}  "
            f"{b:>7.5f} {t:>7.5f} {c:>6.3f}  {doc_id}"
        )

    if trace_rank is not None:
        if not (1 <= trace_rank <= len(s2_list)):
            raise SystemExit(f"Rank must be between 1 and {len(s2_list)}.")
        chosen_id = s2_list[trace_rank - 1][0]
        trace_candidate(terms, raw_by_id[chosen_id], relevance[chosen_id], wt, wa, lam)


def main():
    args = sys.argv[1:]
    if not args:
        run_evaluation()
    elif len(args) == 1:
        show_query(args[0])
    elif len(args) == 2 and args[1].isdigit():
        show_query(args[0], int(args[1]))
    else:
        print("Usage: python3 main.py [QUERY_ID [S2_RANK]]")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
