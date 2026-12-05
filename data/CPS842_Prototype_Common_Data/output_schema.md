# Common output schemas — both datasets, both project formats

Use UTF-8 CSV with headers and standard quoting. dataset is PA3 or CF; split is development or evaluation; system is S0,S1,S2. Preserve query_id/doc_id exactly.

- rankings.csv: dataset,split,query_id,system,rank,doc_id,score. Return every candidate once; preserve unrounded scores.
- per_query.csv: dataset,split,query_id,system,ndcg_at_10,mrr_at_10. 150 evaluation rows and 150 final-development rows for the core systems.
- summary.csv: dataset,system,evaluation_query_count,mean_ndcg_at_10,mean_mrr_at_10. Three rows; each n=50.
- comparisons.csv: dataset,comparison,wins,ties,losses. S1-S0 and S2-S1; each totals 50.
- development_trials.csv: dataset,system,wt,wa,lambda,mean_ndcg_at_10. PA3: 9 S1 + 3 S2 trials; CF: 3 S1 + 3 S2 trials. Lambda blank for S1.
- config.json: dataset,source_manifest,development_query_count,evaluation_query_count,wt,wa,lambda,freeze_timestamp,software_versions. Include bug-fix/rerun notes.
- group_members.csv: full_name,student_id,contribution. 1–3 rows.
- Research Paper also submits diagnostic_groups.csv: dataset,diagnostic,group,system,query_count,mean_ndcg_at_10,mean_mrr_at_10. Define groups before evaluation; include absent groups with count=0 and metrics blank (NA), never fabricated zero means. Group counts per system sum to 50.
- Bonus: separate extension/ directory, declared plan/configuration, code, raw outputs and analysis. Do not mix extra variants into the three-row core summary.

Prototype ZIP: System_Brief.pdf (2–3 pages), Demo.mp4 (3–5 min) or tested course-accessible link, source/notebook, README, environment, results, configuration and group member file.
Research Paper ZIP: Paper.pdf (6–8 pages), source/notebook, README, environment, results/diagnostic, configuration and group member file. No required video, separate source matrix or search log.
