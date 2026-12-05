# CPS842 Final Project Data Options — current specification

Both Prototype and Research Paper groups choose ONE dataset: PA3 or CrowdFlower. Both datasets are assessed with the same base rubric within the chosen project format (100 points). Both are eligible for 0–10 points of evidence-based optional bonus. Choosing CF alone earns no points; PA3 has no grade ceiling. The current PPT specifications supersede older assessment wording in PA3_PROTOCOL.md.

## PA3 option — ready to use
The files development.jsonl, development_qrels.jsonl, evaluation.jsonl and evaluation_qrels.jsonl in this directory are the supplied PA3 subset: 50 development queries and 50 different evaluation queries, 477 and 474 query-candidate pairs respectively. They contain prepared body-hit/title/anchor features, not full webpage text. Existing data files and IDs have not changed. See PA3_PROTOCOL.md for source and feature-score details.

## CrowdFlower option — official Kaggle download only
Download train.csv.zip at https://www.kaggle.com/competitions/crowdflower-search-relevance/data and unzip it. Use labeled train.csv only. No course preparation script is required or supplied.

Common selection: strip outer whitespace from query strings; list distinct query texts in their FIRST-APPEARANCE order in the original train.csv. The first 50 query groups are development (D001–D050); the next 50 are evaluation (E001–E050). Keep ALL rows for each selected query, including missing descriptions. Preserve original row IDs as doc_id and preserve title/description text. Map original rating r to relevance=r-1. Do not replace or sample queries or candidate rows. Record the source CSV checksum and selected query list in your submission.

Students implement loading, prescribed HTML cleaning, missing-text handling and feature generation. The raw CF CSV is obtained from Kaggle and is NOT included in this ZIP. PA3 remains ready to use.

## Shared task and fixed models
Implement S0 BODY, S1 FIELDS and S2 PROXIMITY. Use the PPT's fixed formulas, preprocessing and tie rules. PA3 uses supplied features; CF requires Python HTMLParser-based visible-text cleaning, missing-text handling and query-term feature construction. Set CF anchors=[] and A=0; CF wa is fixed at 0. PA3 S1 has 9 weight trials; CF S1 has 3; both then have 3 lambda trials. Freeze using development only and evaluate every model on all 50 evaluation queries. Both are candidate-ranking tasks, not full-corpus retrieval.

## Shared metrics
nDCG@10: gain=2^relevance-1, discount=log2(rank+1), ideal order from the full supplied candidate set; zero ideal gain gives zero and the query remains in the mean. MRR@10: relevance>=1 defines a relevant candidate; first hit in top 10 or zero. Macro-average over exactly 50 evaluation queries. Sort scores descending, then doc_id ascending by Unicode code-point order. Use unrounded scores. Win/tie/loss threshold is 1e-12; compare S1-S0 and S2-S1.

## Output and project-format requirements
See the current Prototype or Research Paper PPT for the final requirements. Prototype requires code, a 3–5 minute actual-system video, a 2–3 page System_Brief.pdf and results. Research Paper requires a complete 6–8 page experimental Paper.pdf, code/results and one prescribed question-specific diagnostic; no video is required. Both use rankings.csv, per_query.csv, summary.csv, comparisons.csv, development_trials.csv, config.json and a data manifest. Prefix output schemas with dataset (PA3 or CF), including configuration and chosen dataset in reports. Include 150 core evaluation per-query rows (3 systems × 50 queries).

## Optional bonus — same standard for either dataset and format
Base mark /100 + earned bonus 0–10. No automatic or partial bonus for a dataset name. Choose one extra controlled extension from the PPT: title-only ablation; proximity lambda sensitivity; or (CF only) raw-markup versus cleaned-text study. The paper's required query-group diagnostic and routine data cleaning are BASE work, not bonus. Bonus allocations: extra experiment 4, additional validation 3, extension-specific analysis 3. Negative results may earn full bonus when the evidence is sound. Maximum before penalties is 110/100; do not normalize by 110.

## Groups, submission and deadline
Group size 1–3. All names, IDs and contributions on report/paper page 1; all names and IDs also on the D2L submission page/comment. Include group_members.csv. Exactly one designated member submits the group ZIP. If multiple members submit the group's work, ALL such submissions incur the 30% penalty, applied once as (base+bonus)*0.70. A same-submitter replacement upload is not a second-member duplicate. Deadline: December 18, 2026, 11:59 p.m., Toronto time (EST). Course late/accommodation/consideration rules continue to apply.
