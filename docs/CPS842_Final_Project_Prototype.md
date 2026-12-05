# Prototype Project

CPS842 / INFORMATION RETRIEVAL AND WEB SEARCH

Choose PA3 or CrowdFlower. Build, evaluate and demonstrate your system.

Student specification · Submission guide · Full rubric · FAQs

Groups of 1–3 \| December 18, 2026, 11:59 p.m. Toronto \| Base 100 + bonus 0–10

---

## 02. What makes a successful Prototype project?

**START HERE**

### 01. Build a working system

Choose PA3 or CF. Implement the three fixed rankers with a usable CLI or notebook. Trace how an input query becomes a ranked list.

### 02. Demonstrate and evaluate

Show your actual system in a 3–5 minute video. Provide the common 50-query evaluation and explain real successes and failures.

### 03. Make it reproducible

Submit code, run instructions, raw results and a concise 2–3 page system brief. A polished website is optional; a recorded slide deck alone is not a system demonstration.

> Choose one project format, one dataset. Base /100 plus optional evidence-based bonus /10.

---

## 03. What do we choose, and what stays fixed?

**PROJECT & DATA CHOICES**

| Decision | Your options / shared rule |
| --- | --- |
| Project format | Choose ONE: Prototype (working system + video) OR Research Paper (complete experimental paper). |
| Dataset | Choose ONE: PA3 (prepared webpage features) OR CrowdFlower (raw product titles/descriptions). |
| Query split | Use the fixed 50 development + 50 evaluation queries for the chosen dataset. |
| Core comparison | All groups implement S0 BODY, S1 FIELDS and S2 PROXIMITY under the shared protocol. |
| Marking | Same base rubric for PA3 and CF within your format: 100 points. Optional evidence-based bonus: 0–10. |

> A PA3 project can earn 100/100 and is also eligible for bonus. Dataset choice itself earns no points.

---

## 04. Who is in the group, and who submits?

**GROUPS & DEADLINE**

### 01. Group size: 1–3

Choose one format and one dataset per group. Requirements do not scale with group size. Identify each member’s specific contribution.

### 02. Identify all members

List every member’s full name and student ID on report/paper page 1 AND on the D2L submission page/comment. Also include group_members.csv.

### 03. Only one submitter

Choose one designated member to upload the group’s ZIP. Other members must not submit copies. Multiple-member submissions incur a 30% penalty for all involved submissions.

> Due December 18, 2026, 11:59 p.m. Toronto time (EST). Groups of 1–3; one designated submitter.

---

## 05. How do PA3 and CrowdFlower differ?

**DATASET OPTIONS**

| Aspect | PA3 | CrowdFlower (CF) |
| --- | --- | --- |
| Starting point | Prepared title/body-hit/anchor features | Raw product_title and product_description |
| Main workload | Load features; implement ranking and evaluation | Clean text; construct body/title features; rank and evaluate |
| Raw page / product text | No full webpage body | Product descriptions available; some are missing or contain HTML |
| Labels | Original fractional relevance, 0–3 | Original median rating 1–4; map to relevance r−1 |
| Peer comparison | Compare with PA3 groups | Compare with CF groups |

> Both are candidate-ranking experiments. Do not compare metric values across the two datasets as a leaderboard.

---

## 06. Where do we download and split the data?

**COMMON DATA**

| Dataset | Required source and split |
| --- | --- |
| PA3 | Use the supplied PA3 JSONL files: D001–D050 development; E001–E050 evaluation. |
| CF download | Download train.csv.zip from the official Kaggle link below and unzip it. Use labeled train.csv only; not the competition test.csv. |
| CF fixed query groups | Strip outer query whitespace. List distinct query texts in FIRST-APPEARANCE order in train.csv. First 50 → development; next 50 → evaluation. |
| Keep every matching row | For each selected query, keep ALL its rows, title/description text, original row IDs and ratings. Assign D001–D050 / E001–E050 in selection order. |
| Preparation and record | Implement your own loading/cleaning/features. Record source checksum and selected query list. No course preparation script is required. |

> Official Kaggle download: https://www.kaggle.com/competitions/crowdflower-search-relevance/data

---

## 07. What exactly is the CrowdFlower challenge?

**CF PREPARATION**

### 01. Clean the provided text

Use Python HTMLParser to collect visible text from title/description, skipping script/style content and separating text fragments by spaces. Decode HTML character references.

### 02. Handle missing descriptions

An empty description becomes an empty body. Keep the candidate and original label. Record missing-text counts; do not silently discard rows.

### 03. Build the same feature schema

Lowercase and split cleaned text on whitespace. Body length is the description-token count; body_hits records query-term positions (0-based). Title is cleaned text. Set anchors=[] and A=0.

> Do not stem or remove punctuation/stopwords. Raw text → cleaned text → features must be reproducible and auditable.

---

## 08. How should PA3 features be interpreted?

**PA3 PREPARATION**

| Field | Required handling |
| --- | --- |
| query / title | Lowercase and split on whitespace; keep punctuation and stopwords. Deduplicate query terms. |
| body_hits / body_length | Use supplied term positions and length. Deduplicate positions before counting. Missing terms have zero frequency. |
| anchors | Anchor frequency and token length are multiplied by each anchor’s count. |
| Excluded fields | Do not fetch live URLs or use URL tokens, headers, PageRank, dictionary pickles or external text. |
| Scope | Rerank each query’s provided candidates; supplied historical features and labels define the task. |

> PA3 saves preparation time. It does not impose a grade ceiling or reduce access to bonus points.

---

## 09. What are B, T and A?

**SHARED SCORING**

| Quantity | Exact definition |
| --- | --- |
| Q | Distinct lowercase whitespace-split query tokens; count each query term once. |
| B: body feature | sum over t in Q of ln(1+tf_body(t)) / (L_body+500). |
| T: title feature | sum over t in Q of ln(1+tf_title(t)) / (L_title+10). |
| A: anchor feature | sum over t in Q of ln(1+tf_anchor(t)) / (L_anchor+10). CF sets A=0. |
| TF and length | Body TF = distinct hit count. Title TF/length use title tokens. Anchor TF/length sum count-weighted tokens. |

> Use natural logarithms. These are defined feature rankers, not TF-IDF/BM25; do not add IDF or other normalization.

---

## 10. Which three systems are required?

**CORE SYSTEMS**

| System | Fixed definition |
| --- | --- |
| S0 BODY | score=B. No tuning. |
| S1 FIELDS | score=B + wt\*T + wa\*A. Select weights on development queries only. For CF, wa=0. |
| S2 PROXIMITY | score=S1\*(1+lambda\*C). Keep selected S1 weights; tune lambda on development only. |
| Proximity C | For at least 2 distinct query terms, find shortest body window covering ALL terms: C=\|Q\|/(last−first+1). Missing a term or one-term query → C=0. |
| Ranking | Return every candidate exactly once. Sort by unrounded score descending, then doc_id ascending by Unicode code-point order. |

> Example: term positions 10 and 13 give span 4, C=0.5. S1=0.2 and lambda=1 give S2=0.3.

---

## 11. Which parameters may we tune?

**DEVELOPMENT & FREEZE**

| Stage | Required procedure |
| --- | --- |
| PA3 S1: 9 trials | wt in {0.5,1,2}; wa in {0,0.5,1}. Evaluate every combination on all 50 development queries. |
| CF S1: 3 trials | wt in {0.5,1,2}; wa=0. Evaluate every choice on all 50 development queries. |
| S1 selection | Highest mean development nDCG@10; ties within 1e-12 prefer smaller wt, then smaller wa. |
| S2: 3 trials | Keep selected S1 weights; lambda in {0,0.5,1}. Highest development nDCG@10; ties prefer smaller lambda. |
| Freeze → evaluate | Save parameters and freeze time, then score S0/S1/S2 on every one of the 50 evaluation queries. |

> No per-query tuning or evaluation-driven parameter changes. Document bug fixes and rerun all affected results.

---

## 12. What exactly do we measure?

**FIXED EVALUATION**

| Metric / rule | Definition |
| --- | --- |
| Relevance labels | PA3: use original grade. CF: relevance=median_relevance−1, so original rating 1 becomes 0. |
| nDCG@10 (primary) | DCG=sum (2^relevance−1)/log2(rank+1), ranks 1–10. Ideal order sorts ALL supplied candidate labels. Zero IDCG → score 0. |
| MRR@10 (secondary) | Relevant means transformed relevance &gt;=1. Reciprocal rank of first relevant candidate in top 10; otherwise 0. |
| Macro-averaging | Mean across all 50 evaluation queries, including zeros. Missing ranks in short candidate lists contribute 0. |
| Win / tie / loss | For per-query nDCG: compare S1−S0 and S2−S1. Threshold +/-1e-12; each comparison totals 50. |

> Save unrounded values; display means to 4 decimals. Never treat unjudged external documents as nonrelevant.

---

## 13. Which evidence must be submitted?

**SHARED RESULT FILES**

| File | Required contents |
| --- | --- |
| rankings.csv | dataset,split,query_id,system,rank,doc_id,score; all candidates and all three systems. |
| per_query.csv | dataset,split,query_id,system,ndcg_at_10,mrr_at_10; 150 evaluation rows for core systems. |
| summary.csv; comparisons.csv | Three system means (each n=50); two win/tie/loss rows (each totals 50). |
| development_trials.csv | Every prescribed trial and its mean development nDCG@10; retain final development results too. |
| config.json; manifest | Dataset/version/checksums, chosen weights/lambda, freeze time, software versions and corrections. |

> The same result schemas apply to both datasets and both project formats. Clearly label any extra experiment.

---

## 14. What exactly does the Prototype group hand in?

**PROTOTYPE DELIVERABLES**

| Required item | Contents |
| --- | --- |
| System_Brief.pdf | 2–3 pages including identity on page 1; design, dataset, methods, result table and limitations. References excluded. |
| Demo.mp4 | 3–5 minute narrated recording showing the actual system running; one video per group. |
| Code + README + environment | All required source/notebook; setup and one documented reproduction workflow. |
| evaluation/ | Shared result files, configuration, source manifest and any separately labeled bonus experiment. |
| group_members.csv | All 1–3 members’ names, IDs and contributions; also list them on D2L. |

> System_Brief uses readable 11–12 pt text and roughly 1-inch margins. Essential results must be visible, not hidden in an appendix.

---

## 15. What should the 3–5 minute video actually show?

**VIDEO DEMONSTRATION**

| Approximate time | Required demonstration |
| --- | --- |
| 0:00–0:30 | Identify the group, PA3/CF choice, system purpose and the three rankers. |
| 0:30–1:45 | Run the actual CLI/notebook. Show a query, candidate IDs, scores and ranking changes. |
| 1:45–2:30 | Trace one feature or proximity-window calculation. CF: briefly show raw text → cleaned text → features. |
| 2:30–3:45 | Show all-50-query evaluation, chosen parameters, and one failure or limitation. |
| 3:45–4:45 | Show the reproduction command/output files and summarize each member’s contribution. |

> Screen narration is enough. No face camera or live presentation is required. Test any linked video using course-access permissions.

---

## 16. What explanation is required beyond a working demo?

**PROTOTYPE ANALYSIS**

### 01. Three traceable query cases

Use evaluation query IDs, result ranks/scores and labels. Include gain, decline and mixed/unchanged behavior where they exist; otherwise explain the missing category.

### 02. Mechanism, not just numbers

Explain which body, title, anchor or proximity evidence moved a result and why that movement helped or hurt. For CF, consider missing or noisy descriptions.

### 03. Honest conclusions

A correct negative result is acceptable. Discuss the fixed candidate pool, 50-query sample and dataset-specific limits. Do not claim full-corpus search performance.

> The baseline need not be beaten. Correctness, valid evidence and explanation determine the base mark.

---

## 17. How is the Prototype marked out of 100?

**RUBRIC OVERVIEW**

| Criterion | Points | Evidence |
| --- | --- | --- |
| Task, data and system design | 10 | Brief, pipeline and protocol understanding |
| Working implementation | 30 | Features, rankers, proximity and edge handling |
| Evaluation and result artifacts | 25 | Development, all-50 evaluation and traceable outputs |
| Analysis and limitations | 15 | Three query cases and justified conclusions |
| Video demonstration | 10 | Actual operation, technical trace and result explanation |
| Reproducibility and system brief | 10 | Fresh run, environment and clear concise report |
| Base total | 100 | Same weights and standards for PA3 and CF |

---

## 18. Design (10) + implementation (30)

**RUBRIC DETAILS 1/3**

### Task, data and design · 10

- **Strong evidence:** Task/protocol 4; data/schema 3; pipeline/design rationale 3. Correctly explains chosen data and shared ranking task.
- **Partial evidence:** Relevant design but important data assumptions or component explanations are incomplete.
- **Weak / missing evidence:** Wrong task/dataset or little evidence of understanding the prescribed system.

### Working implementation · 30

- **Strong evidence:** Feature correctness 10; S0/S1 scores 10; S2 window/boost 5; missing-input and tie handling 5. Show working code.
- **Partial evidence:** Pipeline partly works, but errors or omissions reduce the supported subpoints.
- **Weak / missing evidence:** Core scoring/feature behavior is missing, incorrect or cannot be inspected.

---

## 19. Evaluation (25) + analysis (15)

**RUBRIC DETAILS 2/3**

### Evaluation and artifacts · 25

- **Strong evidence:** Development grid/selection 8; metrics and all 50 evaluation queries 10; rankings/config/output traceability 7.
- **Partial evidence:** Usable evaluation with gaps in tuning discipline, metric correctness, coverage or files.
- **Weak / missing evidence:** Cherry-picked demo only, major leakage, incorrect metrics or unsupported results.

### Analysis and limitations · 15

- **Strong evidence:** Three evidenced cases 6; mechanism-level explanations 5; bounded conclusions/limitations 4.
- **Partial evidence:** Some interpretation, but case evidence or explanations are incomplete.
- **Weak / missing evidence:** Repeats scores without explaining behavior or ignores material failures/limitations.

---

## 20. Video (10) + reproducibility/brief (10)

**RUBRIC DETAILS 3/3**

### Video demonstration · 10

- **Strong evidence:** Actual system run 4; technical feature/window trace 3; full evaluation and failure explanation 3.
- **Partial evidence:** System is shown but one or more required demonstration elements are weak or absent.
- **Weak / missing evidence:** Slides/screenshots alone or no usable evidence of the system operating.

### Reproducibility and brief · 10

- **Strong evidence:** Documented clean run/environment 5; structured brief/results 3; member attribution/source statement 2.
- **Partial evidence:** Results inspectable but setup, documentation or brief needs repair.
- **Weak / missing evidence:** Essential code/run instructions absent, or report/source/member identity cannot be followed.

---

## 21. Does choosing CF automatically earn extra marks?

**BASE MARK + BONUS**

### 01. Both datasets: base /100

Apply the same base rubric within the chosen project format. PA3 has no 95-point cap. Routine required work belongs in the base mark.

### 02. Either dataset: bonus 0–10

Bonus rewards completed additional work and its evidence. Selecting CF alone earns 0. A strong PA3 project may earn the same bonus as a strong CF project.

### 03. Simple calculation

Base 85 + bonus 0 = 85/100. Base 85 + bonus 7 = 92/100. Base 100 + bonus 10 = 110/100. Bonus is optional and is not required for a base mark of 100.

> One group mark; no automatic bonus or partial credit based on the dataset name.

---

## 22. What extra work is eligible for bonus?

**OPTIONAL EXTENSION**

| Choose ONE extension | Keep the comparison controlled |
| --- | --- |
| A. Title-only ablation | Add a title-only ranker score=T; compare it with S0 and S1 on the same 50 evaluation queries. Explain complementary and misleading evidence. |
| B. Proximity sensitivity | Keep S1 weights fixed; analyze lambda={0,0.25,0.5,0.75,1} on development and evaluation. Do not replace the frozen core selection using evaluation scores. |
| C. CF text-cleaning study | CF only: compare raw-markup tokenization with the required cleaned text using the SAME frozen S1 weights and same 50 evaluation queries. |
| Evidence boundary | Declare the extension before its evaluation; preserve code, configuration and outputs. A proposed experiment or unsupported claim earns no bonus. |

> No new datasets, extra model families or open-ended features. Required core experiments cannot be relabeled as bonus work.

---

## 23. How are bonus points actually awarded?

**BONUS RUBRIC /10**

| Additional evidence | Points | Full-credit standard |
| --- | --- | --- |
| Controlled extension | 4 | Runnable extra variant (2), fair same-query comparison (1), complete saved outputs (1). |
| Validation beyond core | 3 | Targeted correctness checks (1), manually traced examples (1), auditable data/configuration provenance (1). |
| Extension-specific analysis | 3 | Explain mechanism (1), investigate counterexamples (1), qualify the conclusion/uncertainty (1). |
| Total optional bonus | 10 | Same scoring for PA3 and CF, Prototype and Research Paper. No double-credit for base requirements. |

> No extra completed evidence → 0. Partial work earns only demonstrated subpoints; 10 requires all criteria. A negative result may earn 10.

---

## 24. How is partial credit assigned consistently?

**SCORING GUIDE**

| Rule | Meaning |
| --- | --- |
| Score named subcomponents | Award points for demonstrated correct work within each allocation; sum the criterion scores to 100. |
| Full / partial / zero | Full: correct, complete evidence. Partial: supported but incomplete/defective work. Zero: absent or unusable evidence. |
| No dataset cap | A strong PA3 submission can earn 100 base points; CF has exactly the same base criteria. |
| No performance gate | Losing to a baseline does not itself lose marks if implementation and analysis are sound. |
| Bonus is separate | Do not move required work out of the base rubric into bonus. Do not count the same evidence twice. |

---

## 25. Who submits, and what must identify the group?

**SUBMISSION**

| Requirement | Rule |
| --- | --- |
| Report / paper page 1 | All members’ full names, student IDs, specific contributions, dataset choice and project format. |
| D2L submission page/comment | List ALL names and student IDs here as well; identify the designated submitter. |
| group_members.csv | One row per member: full_name,student_id,contribution; group size 1–3. |
| Only one member uploads | One ZIP: CPS842_Prototype_&lt;SubmitterStudentID&gt;.zip. Other group members must not submit copies. |
| Duplicate submissions | If multiple members submit the group work, ALL such submissions incur the 30% penalty. |

> Due December 18, 2026, 11:59 p.m. Toronto time (EST). Groups of 1–3; one designated submitter.

---

## 26. How do bonus and duplicate penalties interact?

**FINAL MARK**

### 01. First: base + earned bonus

Calculate the base mark out of 100, then add demonstrated bonus points (0–10). Maximum before penalties is 110/100. Do not normalize by 110.

### 02. Then: duplicate penalty

If multiple group members submit, apply 0.70 to the base-plus-bonus mark, once for the group. Example: (85+7)\*0.70 = 64.4/100. All involved submissions receive the penalty.

### 03. Corrections and course rules

A replacement upload by the SAME designated member is not a second-member duplicate. Course late-submission, accommodation and academic-consideration rules continue to apply.

> Dataset choice is recorded for comparison, not used as a mark multiplier. Peer metric comparisons are within the same dataset.

---

## 27. What can we reuse, and what must we explain?

**TOOLS & ATTRIBUTION**

### 01. Own PA3 code and libraries

Reuse your own permitted assignment code with attribution. Identify existing versus new code. You must explain the prescribed algorithms and reproduce your results.

### 02. Course AI rule

Follow the published course AI rule and any explicit project-specific D2L update. This specification does not authorize AI-authored submitted code, prose or analysis.

### 03. Sources and confidentiality

Cite dataset, methods, code and adapted figures. Do not invent references/results. Never submit secrets or private records. Use only the two prescribed datasets.

> No paid API, GPU, public deployment or original model training is required.

---

## 28. Which common questions are already settled?

**FAQ**

| Question | Answer |
| --- | --- |
| Must everyone use CF? | No. PA3 and CF are equally valid choices. CF requires more text preparation. |
| Does CF automatically earn bonus? | No. Bonus requires completed additional evidence; either dataset is eligible. |
| Can we replace the fixed queries? | No. Keep the selected 50 development and 50 evaluation query groups. |
| Do we need a website or GPU? | No. A usable CLI/notebook and clear video are sufficient. |
| Is a complete research paper required? | No. Prototype requires the short system brief, working system, artifacts and video. |
| Does each member submit? | No. One designated submitter lists every member in the brief and on D2L. |

---

## 29. Can the Prototype be marked from our submission?

**FINAL CHECK**

### 01. System and experiment

Chosen data/split preserved; S0/S1/S2 implemented; all 50 evaluation queries included; configuration and outputs match the brief.

### 02. Video and reproduction

3–5 minute actual-system video works; code and README reproduce results; 2–3 page brief includes cases, limitations and all member identities.

### 03. Submission

One designated member uploads one ZIP and lists everyone on D2L. Any claimed bonus is clearly separate with additional code, outputs and analysis.

> Due December 18, 2026, 11:59 p.m. Toronto time (EST). Groups of 1–3; one designated submitter.
