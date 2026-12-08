> POST-TAG UPDATE 2026-12-08 (supersedes the Tags line, criterion 10 and the Verdict below, which are the text as of the checkpoint commit): git tag --list shows phase-0, phase-1 and protocol-v1; git log shows "(HEAD -> main, tag: protocol-v1, tag: phase-1)" on 758e7ad; git diff protocol-v1 -- docs/protocol.md is empty; push fde95e9..758e7ad with both tags succeeded and git status -sb shows main in sync with origin/main [RAN-USER]. Criterion 10: PASS. VERDICT: UNIT PASSED WITH ONE OWNER WAIVER (criterion 7): 9 of 10 criteria PASS with evidence; criterion 7 is WAIVED and was not demonstrated. The retry is owed before Unit 2.
> OWNER WAIVER (2026-12-08): exit criterion 7 (explain in 2 minutes, without notes, how the project differs from S3-FIFO, LRB, HALP and S4-FIFO, and which hypotheses could be disproved) was NOT demonstrated. The owner's self-test answers were graded PARTLY RIGHT: overclaims on LRB and HALP, an H1 clause that is not in the protocol, and an incomplete H3 answer. The retry was not done. The owner waived the criterion for this checkpoint. It is recorded as WAIVED, not PASS. The retry is owed before Unit 2.

# CHECKPOINT: Unit 1 (Literature review and experiment protocol), blueprint Phase 1
Date: 2026-12-08
Last work commit: ca25a7d (1 inc 13). Checkpoint commit: the commit that adds this file; its hash is shown by `git rev-parse --short phase-1` once the tags exist.
Tags: phase-1 and protocol-v1 (to be created on the checkpoint commit; NOT yet proven)

## Implementation summary
1. Rebuilt docs/REFERENCES.md: 30 rows, each tagged VERIFIED-FULLTEXT (16) or VERIFIED-ABSTRACT (14). No UNVERIFIED row is in use.
2. Built docs/literature-matrix.md: 26 paper rows with the 12 blueprint columns plus a paper column.
3. Read in full: the six supplied papers, S3-FIFO, SIEVE, LRB, HALP, GL-Cache, 3L-Cache, S4-FIFO, LHD, SHARDS and DEAP Cache. The other references are tagged at abstract level.
4. Verified the blueprint 1.9 items by web search. The spacecraft paper is excluded (D-029). Berger2018 was added (D-030).
5. Wrote docs/protocol.md (18 sections): hypotheses H1 to H5 with ways to be disproved, baselines, workloads W1 to W9, real traces R1 to R6, the subsampling rule, metrics, cache sizes, warm-up, statistics, tolerances, the relaxed-Belady label, the learning-helps rule, E1 to E10, golden test and evidence rules, deviation procedure and freeze rule. It fixes amendment A5 (a), (b) and (c).
6. VERIFY found a source conflict (blueprint Phase 7 time split against separate training instances), an undefined fallback heuristic, and wrong phase references. All were fixed in increment 13 (D-040, D-041).
7. Wrote docs/related-work-draft.md: five themes plus a positioning section.
8. 13 increment commits; 7 of them are not pushed yet (push-later rule, D-031).
No code, no data and no experiments exist for this unit.

## Files created / modified
Created:
- docs/literature-matrix.md: one row per paper read, 12 blueprint columns
- docs/protocol.md: the experiment protocol, frozen at tag protocol-v1
- docs/related-work-draft.md: one-page related work by theme, plus positioning
- docs/checkpoints/phase-1.md: this file
Modified:
- docs/REFERENCES.md: rewritten, 30 verified rows
- docs/STATE.md: full replacement at this checkpoint
- docs/decision-log.md: D-028 to D-043 appended
- docs/AMENDMENTS.md: A8 appended as PROPOSED

## Architecture changes
None. Documentation only.

## Commands executed and actual results [RAN-USER]
- git status --short: empty (clean tree before the checkpoint files)
- git log --oneline -15: top is "ca25a7d 1 inc 13: protocol fixes from VERIFY ..."; origin/main is at fde95e9; 7 commits ahead
- git diff --stat origin/main..HEAD: 4 files changed, 473 insertions, 2 deletions (REFERENCES.md, literature-matrix.md, protocol.md 412 lines added, related-work-draft.md 37)
- protocol.md: '^## [0-9]' = 18; 'ASSUMPTION' = 38; TBD/TODO/placeholder = 0; '^### 13\.' = 10; old wording = 0
- REFERENCES.md: VERIFIED-FULLTEXT rows 16; VERIFIED-ABSTRACT rows 14; "UNVERIFIED" only in 2 legend lines
- literature-matrix.md: 28 table lines (header, separator, 26 paper rows)
- related-work-draft.md: 756 words, 6 sections; every cited tag exists in REFERENCES.md
- The identity check of the two similar PDFs (AI-Driven Smart Caching and IEEE-STCR-2025) was run by the assistant [RAN-SANDBOX]: they are the same paper.

## Benchmark / experiment results
n/a. Unit 1 ran no experiments. Environment: unchanged since results/ENVIRONMENT.md (Date 2026-10-28).

## EXIT CRITERIA TABLE
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Read fully: S3-FIFO, SIEVE, LRB, HALP, GL-Cache, 3L-Cache, S4-FIFO, Catcher+, LHD | PASS, with limits | Tagged rows: 16 VERIFIED-FULLTEXT. Limits are listed under Unresolved problems. The reading was done by the assistant, and the rows are the evidence. |
| 2 | Skim ARC, LeCaR, CACHEUS, TinyLFU, SHARDS, GDSF | PASS | RESULT 7 rows (SHARDS full text, the others abstract) |
| 3 | Literature matrix with the 12 blueprint columns, matching the references | PASS | 26 paper rows, each line 14 pieces; first column maps to 26 of 30 reference tags |
| 4 | Verify blueprint 1.9 items, remove the unverifiable | PASS | Increment 2; "UNVERIFIED" only in legend lines |
| 5 | docs/protocol.md covers every required topic and amendment A5 (a), (b), (c) | PASS | 18 headings; Sections 6, 11 and 12 hold A5; RESULT 8 to 13 counts |
| 6 | One-page related-work draft by theme | PASS | 5 themes plus positioning, 756 words |
| 7 | Explain in 2 minutes, without notes, how the project differs from S3-FIFO, LRB, HALP, S4-FIFO, and which hypotheses could be disproved | WAIVED | Owner waiver 2026-12-08. The self-test was graded PARTLY RIGHT. Not demonstrated. |
| 8 | No TBD fields; every reference tagged | PASS | 0 placeholders; 30 of 30 rows tagged |
| 9 | Work committed; tree clean before the checkpoint files | PASS | git status --short empty; commit ca25a7d |
| 10 | Tags protocol-v1 and phase-1 exist on the checkpoint commit | UNVERIFIED | They do not exist until the commands in the to-do list are run |

## Verdict
UNIT NOT PASSED YET. 8 of 10 criteria are PASS with evidence. Criterion 7 is WAIVED by the owner on 2026-12-08 and was not demonstrated. Criterion 10 (tags) is UNVERIFIED. The unit becomes PASSED WITH ONE OWNER WAIVER (criterion 7) when `git tag --list` shows phase-1 and protocol-v1 on the checkpoint commit. If they do not exist, the unit is not passed.

## Unresolved problems
1. Criterion 7 was waived, not demonstrated. The retry is owed before Unit 2.
2. The tags do not exist until the to-do commands are run.
3. Reading limits: S3-FIFO references after [109] not read; S4-FIFO appendices and figures not seen; HALP read from an author-hosted copy; Catcher+ appendices are not in the PDF; Berger Section 2.4 not seen; ARC, LeCaR, CACHEUS, TinyLFU, GDSF, Twitter, CacheLib, Glider, Hashemi and Berger are tagged at abstract level.
4. The related-work draft does not cite the supplied papers Catcher+, RoCoCache, EdgeFlow, CXL-KV, UMap and STCR2025. The distributed-caching theme is thin. Hawkeye, JointLearn2025, Karger1997 and Raft have references but no matrix rows.
5. The protocol has 38 ASSUMPTION lines. Several thresholds have no source: 5% throughput loss (H4), 5% guard margin (H5), 2% and 1% (H2, H3), and the E-block grids. Changing any of them is a DEVIATION.
6. Workload generator parameters (Unit 2) and baseline configurations (Unit 4) are fixed later by rule, not at protocol-v1.
7. Trace licences were read from stored page copies dated early October 2026 and must be re-read on the day of download. The MSR and Tencent field lists, the Wikimedia terms and the FIU terms were not seen.
8. LRB's boundary figure ("2 to 3 times the cache size") was not re-checked for its unit; Section 12.4 is our own adaptation and is reviewed again in the Phase 7 unit.
9. RoCoCache journal name: the PDF says "IEEE Transactions on Networking"; other records say IEEE/ACM. No rename notice was seen.
10. Decision-log dates for D-028 to D-043 are the date the rows were written (2026-12-08); the commit hashes show when each decision was made (see D-022).

## Assumptions
- Shell is PowerShell; dates come from Get-Date. Fallback heuristic is S3-FIFO (D-041). The data split is 50% / 20% / 30% (D-040). Cap of 5,000,000 requests per real trace (D-032).

## Decisions made
D-028 to D-043 in this unit. Amendments applied: A1 to A7. Proposed: A8 (pairing by trace, Phase 14 wording), decided by the owner. Deviations: D-039 and D-043.

## Research implications
No hypothesis was tested. H1 to H5 each have a pre-registered way to be disproved (protocol Section 3 and Section 13). No performance claim is supported. Everything from papers is Author-reported. The positioning stays narrow: S4-FIFO, DEAP Cache and JointLearn2025 already cover parts of the idea, and our contributions are claims to be tested, each of which may end as not supported.

## Interview questions this unit prepares you for
1. Why write the experiment protocol before running any experiment?
2. Why sample a trace by key hash and not take the first N requests?
3. Why is Belady's OPT optimal only for uniform sizes, and what do we use otherwise?
4. What is a time-based split, and what goes wrong with a random split?
5. How do you decide that a learned policy "helps"?

## Viva questions this unit prepares you for
1. Why is this not just LRB or HALP?
2. What would disprove H1, and why is a win on the uniform-random control not a win?
3. Why S3-FIFO as the fallback and baseline?
4. Why a 0.5-point tolerance, and why the mean of 5 repetitions?
5. Which of your thresholds have no source, and what happens if you change one after seeing results?

## Concepts I learned; what I should be able to explain without Claude
Reading a systems paper; Belady, relaxed Belady and Belady-size; key-hash spatial sampling (SHARDS idea); the two forms of miss-ratio reduction; percentile bootstrap, Wilcoxon signed-rank with Holm, and why at least 6 units are needed; data leakage and time splits; pre-registration and the deviation procedure; evidence tags.

## Next unit
Unit 2: Workloads and traces (blueprint Phase 2). BLOCKED until the criterion-7 retry, the redone check questions (Q1 to Q3) and the learning notes plus exam (pass mark 18 of 24) are done.
Carry into Unit 2: docs/checkpoints/phase-1.md, docs/STATE.md, `git tag --list` output, protocol Sections 5 and 6, and a packet from `python tools/make_context_packet.py --unit 2`.