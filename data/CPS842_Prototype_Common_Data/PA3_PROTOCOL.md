# CPS842 Prototype: Common Data and Fixed Protocol (v2)

## PA3 task and scoring protocol
PA3 groups rerank the supplied candidate URLs for each supplied query. This is a fixed-candidate ranking experiment, not full-corpus retrieval. Use this package only: 50 development queries and a separate set of 50 evaluation queries. Do not invent, delete, paraphrase, substitute or append queries. Do not crawl URLs, use external documents, import other PA3 examples, train an LLM, or use embeddings. Labels describe historical pages, not today's live pages.

## Data files
- development.jsonl: 50 query records, IDs D001–D050.
- development_qrels.jsonl: original graded relevance labels for these candidates.
- evaluation.jsonl: 50 held-out query records, IDs E001–E050.
- evaluation_qrels.jsonl: evaluation labels, used only after settings are frozen.
- manifest.json: counts, provenance and SHA-256 checksums.
- output_schema.md: exact submission artifact schemas.

Each query record contains query_id, query and candidates. Each candidate contains doc_id (the unchanged URL), title, body_length, body_hits (term → integer position list) and anchors (text, count). Missing text/positions are empty; missing numeric lengths/counts are zero. Preserve original IDs and labels. Relevance grades can be fractional; do not round them.

## Source and selection
Source: the instructor's CPS842 PA3 course release, derived from the Stanford CS276 ranking data already used in this course. Retain course-source attribution. This is a course-use subset, not a newly licensed public dataset. No raw page text or dictionary/pickle files are required.
Development: first 50 fully judged distinct query records in pa3.signal.train, in source order. Evaluation: first 50 fully judged distinct query records in pa3.signal.dev that do not occur in development, in source order. A query is eligible only when every supplied candidate has an original relevance label; eligibility uses label availability, not performance. All distinct candidate URLs and their matching original relevance labels are retained. Repeated URL records retain the last record, matching the original course loader. See manifest.json for original ZIP checksum and actual pair counts. Query IDs are course-local identifiers.

## Shared preprocessing
For the query, title and anchor text: lowercase and split on whitespace; retain punctuation, stopwords and single-character tokens. No stemming. Deduplicate query tokens, retaining first occurrence order. Body-hit keys are compared to these tokens exactly. Deduplicate body positions before counting. Do not tokenize or score URL strings. Ignore headers and PageRank.
For each candidate d and distinct query-term set Q:
- tf_body(t) = number of distinct supplied body positions for t.
- tf_title(t) = count of t among title tokens.
- tf_anchor(t) = sum over anchors of (anchor count × count of t in that anchor's tokens).
- L_body = supplied body_length; L_title = number of title tokens; L_anchor = sum over anchors of (anchor count × number of tokens in anchor text).
- B = sum(t in Q) ln(1 + tf_body(t)) / (L_body + 500).
- T = sum(t in Q) ln(1 + tf_title(t)) / (L_title + 10).
- A = sum(t in Q) ln(1 + tf_anchor(t)) / (L_anchor + 10).
All logarithms in these three feature formulas are natural logarithms. Denominators are candidate-specific and remain fixed across query terms. Do not add IDF or apply extra normalization. These are defined feature-based rankers; do not call them TF-IDF, BM25 or BM25F.

## Exactly three required systems
S0 BODY: score = B; no tuning.
S1 FIELDS: score = B + wt*T + wa*A. On the 50 development queries evaluate all 9 combinations: wt in [0.5,1,2], wa in [0,0.5,1]. Select the combination with highest mean development nDCG@10. Use unrounded values. Ties within 1e-12: smaller wt, then smaller wa.
S2 PROXIMITY: keep the selected S1 weights. score = S1 * (1 + lambda*C). For two or more distinct query terms, if all have body positions, W is the smallest inclusive span (max position - min position + 1) containing every distinct term; C = |Q|/W. Otherwise C = 0 (including one-term queries). On development only choose lambda in [0,0.5,1] using highest mean nDCG@10; ties within 1e-12 choose smaller lambda. This is three additional trials, not a joint search of all weights again.
For every system, score every candidate. Sort by unrounded score descending, then doc_id ascending in Unicode code-point order. Return every candidate once. Do not drop zero-score candidates or normalize scores across systems.

## Freeze and evaluate
Save selected wt, wa and lambda before opening evaluation relevance labels. Public evaluation labels are supplied for reproducibility, not permission to optimize on them. Tuning or manual query-specific rules based on evaluation performance invalidates the held-out comparison. Record any bug correction and affected reruns.
Run S0/S1/S2 on ALL 50 evaluation queries. Also retain all development trials. No smaller sample and no replacement query set is accepted.

## Exactly two shared effectiveness metrics
Primary: nDCG@10. gain(r)=2^r-1; discount at rank i=log2(i+1). IDCG@10 is the descending ideal order of ALL supplied candidate labels for that query. If IDCG is zero, nDCG is zero and the query remains in the mean. Fractional grades are retained. Fewer than 10 candidates: evaluate all available candidates, with missing positions contributing zero.
Secondary: MRR@10. Relevant means original grade >=1. Reciprocal rank of the first such result in the top 10, or zero if none. Macro-average EACH metric over exactly 50 evaluation queries, including zeros. Do not call this full-corpus recall. Candidate-restricted qrels cannot establish full-corpus retrieval performance.
Compare S1−S0 and S2−S1 per query, using nDCG@10. Win: delta > 1e-12; loss: delta < -1e-12; otherwise tie. Each comparison has 50 outcomes. Save unrounded values; display means to four decimals.

## Report and peer comparison
Report every system's mean nDCG@10 and MRR@10, chosen parameters, win/tie/loss counts, and three traceable evaluation cases. Include an improvement if one exists, a decline if one exists, and mixed/unchanged behavior; if a category does not occur, state that and analyze another case. There is no requirement to improve scores. Peer comparison uses the same queries, candidates, metrics, formulas and tie rules. Implementation, correctness, reproducibility and analysis matter; visual design is optional.


## Current assessment requirements

Use the current PPT and README.md for group/submission rules, the Prototype system brief and video, the Research Paper experimental requirements, and base-plus-bonus scoring. Both project formats permit either PA3 or CF. Both datasets may earn 100 base points plus up to 10 earned bonus points.
