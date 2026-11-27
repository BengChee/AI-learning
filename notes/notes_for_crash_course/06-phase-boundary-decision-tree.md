# 06 — The Phase-Boundary Decision Tree (Continue / Clear / Handoff / Subagent / Compact)

Date: 2026-11-08

## The workflow for a new project
```mermaid
flowchart LR
    G[Grilling<br/>agree on the plan] --> I[Implementation] --> Q[QA<br/>tests, typecheck, try it] --> H[Human review]
    H -. changes needed .-> I
```
Each arrow is a **phase boundary**: one piece of work is finished and you need to decide what to do with the context window before starting the next.

---

## The decision tree

```mermaid
flowchart TD
    S([End of a phase:<br/>a piece of work is done]) --> Q1{"1. Can you continue?<br/>Enough smart zone left,<br/>or next task simple enough<br/>for the dumb zone?"}
    Q1 -- Yes --> A1[/"<b>Continue</b><br/>stay in this session"/]
    Q1 -- No --> Q2{"2. Is the context disposable?<br/>Explorations, decisions...<br/>not needed any more?"}
    Q2 -- Yes --> A2[/"<b>/clear</b><br/>empty the context window<br/>(cheapest option)"/]
    Q2 -- No --> Q3{"3. Does the work need to move?<br/>Another agent / harness,<br/>directory, or colleague?"}
    Q3 -- Yes --> A3[/"<b>/handoff</b><br/>write a portable markdown file"/]
    Q3 -- No --> Q4{"4. Can it be done AFK?<br/>Well-scoped enough to run<br/>without you?"}
    Q4 -- Yes --> A4[/"<b>Subagent</b><br/>fresh context does the task,<br/>reports back a summary"/]
    Q4 -- No --> A5[/"<b>/compact</b><br/>summarize and continue<br/>in a fresh window"/]

    classDef keep fill:#d4edda,stroke:#28a745;
    classDef reset fill:#f8d7da,stroke:#dc3545;
    classDef move fill:#d1ecf1,stroke:#17a2b8;
    class A1 keep;
    class A2 reset;
    class A3,A4 move;
    class A5 keep;
```

| # | Question | If yes | What it keeps |
|---|---|---|---|
| 1 | Can you continue? | **Continue** | Everything (the original conversation) |
| 2 | Is the context disposable? | **/clear** | Nothing |
| 3 | Does the work need to move? | **/handoff** | A portable file |
| 4 | Can it run AFK (away from keyboard)? | **Subagent** | Your session stays clean; you only get the subagent's report |
| 5 | (none of the above) | **/compact** | Your intent, as a summary |

---

## Key terms
- **Smart zone vs dumb zone:** model quality tends to drop as the context window fills up. The early part, where the model is sharp, is the "smart zone". The crowded later part, where it starts missing instructions and forgetting earlier details, is the "dumb zone". There's no exact cutoff; it depends on the model and the task. Use `/context` to see how full you are (see [04](04-managing-context-window.md)).
- **AFK (away from keyboard):** the agent can do the task without asking you questions. This needs a clear goal and a way to check the result (tests, typecheck). See [03](03-environment-over-model.md).
- **Subagent:** a separate agent with its **own fresh context window**. It does the work and returns only a short summary, so its exploration doesn't fill up your main session.

---

## My insights

1. **The order isn't random: it starts with the options that lose nothing.** *Continue* loses nothing. *Clear* is the cheapest and resets you fully to the smart zone. *Compact* comes last because it's the "lossy default": it turns the real conversation (a primary source) into a summary (a secondary source).

2. **Make `/clear` safe by writing things down first.** The best way to make step 2 a "yes" is to save decisions to a file *before* clearing: a spec, plan, issue, ADR, or your notes. Then the chat history really is disposable, because the important parts live in the repo. Grilling → write a spec → `/clear` → implement from the spec.

3. **How it maps to the phases:**
   | Boundary | Typical choice | Why |
   |---|---|---|
   | Grilling → Implementation | Write a spec/plan, then **/clear**, or **/compact** if you didn't write one | Implementation needs the decisions, not the back-and-forth |
   | Grilling → a question only code can answer | **/handoff** to a prototype folder, or a **subagent** | Keep the design discussion intact while you test the idea |
   | Implementation → QA | **Subagent** (run tests or review, report back) or **Continue** | QA is well-scoped and can run AFK |
   | QA → Human review | **Continue** | You need the full context to explain the changes |
   | Review → next feature | **/clear** | The new feature doesn't need the old chat |

4. **Subagents are underused.** They're great for "go find X", "run the tests and summarize failures", or "review this diff". They protect your smart zone because only the result comes back, not every file they read.

5. **Handoff is narrow.** Only use it when something **moves** (harness, folder, person, or a forked side task). Otherwise compact. See [05](05-handoff-skill.md).

6. **Check the summary.** With `/compact` and `/handoff`, the next session trusts the summary. Read it and correct anything stated as fact that was never verified.

7. **Tool support varies.** `/clear` and `/compact` are built into Copilot CLI and Claude Code. `/handoff` is Matt Pocock's skill (must be installed). Subagents exist in Claude Code (Task tool), VS Code Copilot (subagents), and Copilot CLI. In VS Code Chat, "clear" means **New Chat (+)**.

---

## Rule: avoid `/compact` in the middle of a phase

> Use the decision tree **at phase boundaries only**. Don't compact partway through grilling, implementation or QA.

**Why**
- In the middle of a phase, the context holds the **work in progress**: half-made decisions, the reason behind the current approach, which files were already checked, what failed and why. A summary loses exactly this.
- After compaction the agent carries on from a **lossy, secondary** picture. It may redo work, revisit settled decisions, or trust things that were never checked.
- At a boundary the work is **finished**, so the summary only needs the outcome (e.g. "spec agreed", "feature done, tests pass"). That's much easier to summarize well.

**How to avoid needing it**
| Technique | How it helps |
|---|---|
| **Make phases small enough to fit the smart zone** | Split big features into thin slices (one issue or one vertical slice per session) |
| **Push exploration into subagents** | Searching and reading files happens in *their* context; only the answer comes back |
| **Write as you go** | Grilling → update the spec file. Implementation → commit often, tick off the plan. The repo holds the state, not the chat |
| **Watch `/context`** | Notice early when you're running out, before the harness **auto-compacts** for you (many harnesses do this near the limit) |
| **Ask for filtered output** | Avoid dumping huge logs or files into the context |

**If you really are about to run out mid-phase**
1. Pause and have the agent write the current state to a **file**: decisions so far, what's done, what's next, open questions. Commit any work in progress.
2. Then `/clear` and start from that file. Or, if you must `/compact`, the important parts are already safe on disk.
3. Read what was written and correct anything stated as fact that wasn't verified.

This turns an uncontrolled compaction mid-phase into a **planned mini-boundary**.

---

## Key takeaway
> At every phase boundary ask, in order: **Continue? → Clear? → Handoff? → Subagent? → Compact.**
> Prefer options that keep context clean, and write decisions to files so clearing is safe.
> **Don't compact mid-phase.** Size phases to fit the smart zone; if you must stop, write state to a file first.
