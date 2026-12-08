# adaptive-cache: standing instructions
@docs/CLAUDE_RULES.md

## Every session
1. Read docs/STATE.md, docs/AMENDMENTS.md and the tail of docs/decision-log.md first.
2. Work only on the current unit and phase. Never start the next phase without owner approval.
3. Work in small increments. Run the tests, then commit one increment at a time.
4. Never push, force-push, amend published commits, rewrite history, or delete tags unless the owner says so in that message.
5. Tag evidence: [RAN-CC] for commands you ran in this session, with the raw output saved under experiments/ or docs/evidence/. [NOT-RUN] for anything you did not run.
6. Performance numbers: only from the owner's own machine, at least 5 repetitions, ENVIRONMENT.md refreshed just before the run, raw output saved (A6).
7. Never invent citations or numbers. Use "we propose and evaluate". Never use "first", "novel" or "outperforms state of the art".
8. STOP and ask the owner when the rules say so (R12): sources conflict, a test fails twice, an interface changes, or a decision cannot be undone.
9. End each increment by updating docs/STATE.md and appending any decisions to docs/decision-log.md.

## Study bank (Claude-written, see docs/learning/README.md)
At each unit end, write the check questions and a model answer to docs/learning/unit-N-study-bank.md. Never record them as the owner's answers or as an exam pass.
