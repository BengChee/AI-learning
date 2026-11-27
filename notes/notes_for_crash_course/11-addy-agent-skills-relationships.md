# Addy Osmani agent-skills: How the Skills Relate

Source: `using-agent-skills` (the guide skill that picks which skill applies to a task) in the addy-agent-skills plugin.

## 1. Skills by phase and the full-feature sequence

- Solid arrows: the order the guide suggests for a full feature.
- Dotted arrows: "use this one alongside" links.

```mermaid
flowchart LR
    META([using-agent-skills<br/>picks which skill to use])

    subgraph DEFINE[Define]
        IM[interview-me]
        IR[idea-refine]
        SDD[spec-driven-development]
        CDD[constraint-driven-development]
    end

    subgraph PLAN[Plan]
        PTB[planning-and-task-breakdown]
    end

    subgraph BUILD[Build]
        CE[context-engineering]
        SRC[source-driven-development]
        II[incremental-implementation]
        DDD[doubt-driven-development]
        FE[frontend-ui-engineering]
        API[api-and-interface-design]
    end

    subgraph VERIFY[Verify]
        TDD[test-driven-development]
        BT[browser-testing-with-devtools]
        DBG[debugging-and-error-recovery]
    end

    subgraph REVIEW[Review]
        CR[code-review-and-quality]
        CS[code-simplification]
        SEC[security-and-hardening]
        PERF[performance-optimization]
        A11Y[accessibility-engineering]
    end

    subgraph SHIP[Ship]
        GIT[git-workflow-and-versioning]
        CICD[ci-cd-and-automation]
        DOC[documentation-and-adrs]
        DEP[deprecation-and-migration]
        OBS[observability-and-instrumentation]
        SL[shipping-and-launch]
    end

    META -.-> DEFINE

    %% Full-feature sequence
    IM --> IR --> SDD --> PTB --> CE --> SRC --> II --> DDD --> TDD --> CR --> CS --> GIT --> DOC --> DEP --> SL
    SDD -.-> CDD

    %% Used alongside implementation
    II -.->|UI work| FE
    II -.->|API work| API
    II -.->|alongside| OBS

    %% Used alongside verification and review
    TDD -.->|browser-based| BT
    CR -.->|security| SEC
    CR -.->|performance| PERF
    CR -.->|accessibility| A11Y
    FE -.-> A11Y
    GIT -.-> CICD
```

## 2. Shortcuts the guide gives

```mermaid
flowchart TD
    START{What's the task?}

    START -->|Bug fix| D1[debugging-and-error-recovery]
    D1 --> D2[test-driven-development]
    D2 --> D3[code-review-and-quality]

    START -->|New feature| F1[spec-driven-development]
    F1 --> F2[planning-and-task-breakdown]
    F2 --> F3[incremental-implementation]
    F3 --> F4[test-driven-development]
    F4 --> F5[code-review-and-quality]
    F5 --> F6[shipping-and-launch]

    START -->|Unclear request| U1[interview-me]
    U1 --> U2[idea-refine]
    U2 --> F1

    START -->|Retiring old code| M1[deprecation-and-migration]
    M1 --> M2[documentation-and-adrs]
```

## How to read them

- Not every task needs every skill. Smaller tasks can skip steps, as the bug-fix path shows.
- `constraint-driven-development` is missing from the guide's phase table and appears only in its decision tree; it is placed in Define here.
- `observability-and-instrumentation` happens during building (steps 7–9 in the guide's list), not after, even though the table lists it under Ship.
