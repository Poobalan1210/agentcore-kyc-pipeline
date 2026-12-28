# Architecture

How the system is put together and why it holds. The rules themselves are in
[DECISION-RULES.md](DECISION-RULES.md), the HTTP interface in [API.md](API.md), and the reasoning
behind each choice (the `D-nn` references) in [DECISIONS.md](DECISIONS.md).

## Principles

1. **Tools record facts; rules decide; agents explain.** The decision engine reads only facts the
   tools wrote to the case record. No code path reads an agent's reply to reach an outcome.
2. **Fail closed.** A check that is missing, stale, unavailable or run against an outdated list
   sends the case to a person. It never counts as a pass.
3. **Limits are enforced where money moves.** The account platform refuses a transaction itself; the
   user interface only shows the answer.
4. **Every decision is sealed.** The record pins the harness, endpoint, policy engine and Gateway in
   force, and is written under S3 Object Lock.
5. **Nothing automated restores an account.** Only a person clears a hold.

## System overview

[![System architecture: the console calls an API; Step Functions runs the agents, the tools record facts, and the rules decide](diagrams/architecture.svg)](diagrams/architecture.svg)

The numbers follow one application from sign-in to monitoring. Also available as a
[PNG](diagrams/architecture.png); edit [`build_architecture.py`](diagrams/build_architecture.py) to
change it. The same system as a compact text diagram:

```mermaid
flowchart TB
    subgraph client["Browser · one console, :5173"]
        APP["Live demo<br/>applicant device + live process"]
        REV["Review queue<br/>reviewers"]
        DEMO["All cases · Demo controls<br/>presenters"]
    end

    subgraph edge["Auth + API"]
        COG["Cognito<br/>reviewers / presenters groups"]
        API["HTTP API + 5 Lambdas<br/>KycApi"]
    end

    subgraph ingress["Ingress"]
        SQS["SQS FIFO"] --> PIPE["EventBridge Pipe"]
    end

    subgraph orchestration["Orchestration — deterministic"]
        SFN1["Phase 1<br/>under 90 s"]
        SFN2["Phase 2<br/>minutes"]
        SFN3["Phase 3 lifecycle<br/>any time"]
        DE["Decision engine<br/>pure rules on facts"]
        BUS["Lifecycle event bus<br/>risk events, list updates"]
    end

    subgraph agents["7 agents — AgentCore harnesses"]
        P1["Documents · Identity · Fraud · Pre-Screen"]
        P2["Compliance · Notify"]
        BR["Briefing (review path only)"]
    end

    subgraph gw["Gateways — Cedar per jurisdiction"]
        TOOLS["6 evidence tools<br/>read the case, record facts"]
    end

    subgraph data["Data"]
        DDB[("Case record<br/>facts + decisions")]
        ACC[("Account platform<br/>postures + holds")]
        S3[("Evidence + audit records<br/>Object Lock")]
        SSM[("Runtime controls<br/>faults · list update")]
    end

    APP & REV & DEMO --> COG
    APP & REV & DEMO --> API
    API --> SQS
    PIPE --> SFN1 --> SFN2
    BUS --> SFN3
    SFN1 --> P1
    SFN2 --> P2
    SFN1 & SFN2 & SFN3 --> BR
    SFN3 --> P1
    P1 & P2 --> TOOLS --> DDB
    SFN1 & SFN2 & SFN3 --> DE
    DE -.reads facts.- DDB
    SFN1 & SFN2 & SFN3 --> ACC
    SFN1 & SFN2 & SFN3 --> S3
    API --> SSM
    TOOLS -.reads.- SSM
```

## The stacks

Stage 1 is nine stacks; stage 2 is the Cedar policies, which must name Gateway ARNs that only
exist after stage 1 (Cedar forbids wildcard resources). `make deploy` runs both.

| Stack | What it creates |
|---|---|
| `KycFoundation` | KMS keys, evidence buckets (Object Lock **at creation**, irreversible; retention per `evidenceLock`), biometric bucket (24-hour lifecycle), case table, IAM roles |
| `KycTools` | The tools Lambda (six evidence tools), the account platform Lambda and table, the runtime-control parameters |
| `KycGateways` | Four AgentCore Gateways (US/UK/AU/JP) and their policy engines, attached LOG_ONLY until checked |
| `KycHarnesses` | Seven AgentCore harnesses and their pinned endpoints |
| `KycOrchestration` | Phase 1 and Phase 2 state machines, the decision engine, the audit writer, the review queue |
| `KycIngress` | SQS FIFO queue and the Pipe that starts Phase 1 |
| `KycLifecycle` | The lifecycle event bus, its archive, the Phase 3 state machine, the decision history table |
| `KycAuth` | Cognito user pool (`reviewers`, `presenters`), identity pool for the liveness detector |
| `KycApi` | HTTP API, JWT authorizer, five Lambdas (liveness, intake, review, accounts, demo), and the KMS HMAC key intake hashes the device and network with (D-41) |
| Stage 2 (no stack) | Cedar policies, 9 per jurisdiction's engine (6 tool permits, a prompt-attack guardrail, 2 content filters), created by `policies/deploy_stage2.py` with boto3. CloudFormation's handler for this resource type failed the stage, so `KycPolicies` exists only for the tests and is never deployed. No PII suppression yet: no tool declares an output schema for it to scan (D-34) |

## The agents and the tools

| Agent | Phase | Model (US) | Tool | Its fact |
|---|---|---|---|---|
| Documents | 1 | Nova Lite | `s3_get_document` | `documentExtraction` — Textract text and the MRZ, check-digit verified |
| Identity | 1 | Nova Lite | `rekognition_compare_faces` | `factFaceMatch` — match and a similarity band, never a raw score |
| Fraud | 1 | Nova Lite | `velocity_check` | `factVelocity` — how many different people applied from this device and this network in 24 h, from keyed hashes intake captures (D-41); `NOT_ESTABLISHED` when it could not capture them |
| Pre-Screen | 1, 2, 3 | Nova Lite | `sanctions_screen` | `factScreening` — exact and variant matching, every alert classified, every exclusion reasoned |
| Compliance | 2 | Nova 2 Lite (reasoning) | `pep_lookup`, `adverse_media` | `factPep`, `factAdverseMedia` |
| Notify | 2 | Nova Micro | — | The customer message, checked by the tipping-off guard |
| Briefing | review | Nova Lite | — | The reviewer briefing, written from the facts |

The rules (`decision-engine/`) read only the facts. Missing, stale, not-performed or
against-an-outdated-list facts all route to a person; none can approve. Outside the US the build
routes every case to a reviewer for the jurisdiction (`DECIDED_JURISDICTIONS`).

Every agent runs with memory disabled, a 900-second maximum session life and a 120-second idle
timeout. Phase 1 agents run at temperature 0; the Compliance agent uses high reasoning effort, for
which the service does not accept a pinned temperature.

### Tool contract

The six evidence tools share one Lambda (`kyc90-tools`, `live` alias) behind the AgentCore Gateways.

| Tool | Gateway target | Agent input | What it does | Rate limit per minute |
|---|---|---|---|---|
| `s3_get_document` | `DocumentStore` | `applicantId`, optional `bucket` and `key` of a listed document | Textract, then parses the MRZ and verifies its check digits | 600 |
| `rekognition_compare_faces` | `FaceCompare` | `applicantId` | Document portrait against the liveness frame; match at 90 or above, returned as a band | 300 |
| `velocity_check` | `VelocityStore` | `applicantId` | People per device and per network in 24 hours; critical at 5 and 10 | 600 |
| `sanctions_screen` | `SanctionsScreen` | `applicantId`, the name as the agent read it | Screens the identity **on the record**, not the name supplied | 600 |
| `pep_lookup` | `PepList` | `applicantId` | Politically exposed persons and their associates | 120 |
| `adverse_media` | `AdverseMedia` | `applicantId` | Attributes an article only if a birth date or country also agrees | 60 |

A tool answers with a status of `OK`, `EMPTY`, `UNAVAILABLE` or `INVALID`. Gateway rate limits fail
open and are a cost control only; Cedar is the security control. Schemas are in
[`tools/tool_schemas.py`](../tools/tool_schemas.py).

## Workflows

Three Step Functions Standard workflows, defined as data in [`infra/kyc/asl.py`](../infra/kyc/asl.py).
The diagrams show the main path; most steps also have an error route to a reviewer.

### Phase 1: provisional decision

```mermaid
flowchart LR
    Q["SQS FIFO + Pipe"] --> L["Load and claim case"]
    L --> C{"Preconditions"}
    C -->|"selfie or ID missing"| SU["Ask applicant"]
    C -->|"outside the US"| RG["Review"]
    C --> P["4 agents in parallel"]
    P --> T["Reload facts, apply rules"]
    T -->|approve| W["Seal record"] --> O["Open limited account"] --> P2["Start Phase 2"]
    T -->|reject| R["Decline"]
    T -->|step-up| SU
    T -->|"review, or any failure"| RG
    RG --> B["Briefing agent"] --> H["Wait for a person"]
    H -->|approve| O
    H -->|reject| R
    H -->|"ask for more"| SU
```

The record is sealed **before** the account opens. If sealing fails, the case goes to a reviewer.

### Phase 2: full decision

```mermaid
flowchart LR
    S["Notify: account open"] --> LC{"Screened against<br/>the current list?"}
    LC -->|no| RS["Re-screen"] --> CR
    LC -->|yes| CR["Compliance agent<br/>PEP + adverse media"]
    CR --> FT["Apply rules"]
    FT -->|"low risk"| A["Lift all limits"]
    FT -->|"medium risk"| E["Lift transfers,<br/>keep deposit ceiling"]
    FT -->|"unusable item"| T["Tighten"]
    FT -->|prohibited| F["Freeze"]
    FT -->|"high risk or failure"| RV["Review"]
    A & E & T & F & RV --> N["Notify outcome"]
```

### Phase 3: lifecycle re-assessment

An event on the `kyc90-lifecycle` bus starts one execution per customer: re-screen, apply the rules,
append to the decision history, then act. A confirmed match freezes the account **first** and goes to
a person after. Onboarding decisions are never rewritten; each event adds a new version.

Events have detail type `SanctionsListUpdate` or `TransactionRiskEvent`:

```json
{
  "eventId": "LIST-UPDATE-2026-12",
  "eventType": "SANCTIONS_LIST_UPDATE",
  "severity": "HIGH",
  "customerId": "APP-<sub>-<applicationId>",
  "occurredAt": "2026-12-02T18:04:05Z"
}
```

`severity: CRITICAL` freezes whatever the screening finds. A repeated event for a customer is
recognised by its `eventId` and `occurredAt` and ignored.

### Human review

A review is an SQS message carrying a Step Functions task token, and waits up to seven days. A small
Lambda copies the token to the case record, so looking at the queue never consumes it. The first
decision wins through a conditional write; the second reviewer gets a conflict naming the first. If a
case already has a review open, the next one waits for it.

### Timeouts and retries

| What | Value |
|---|---|
| Phase 1 agent | 90 s each, in parallel |
| Compliance agent | 600 s |
| Briefing agent | 60 s, and never delays the applicant |
| Phase 3 re-screen | 120 s |
| Agent throttling | 3 retries, from 2 s, doubling |
| Lambda and DynamoDB transient faults | 3 retries, from 1 s, doubling |
| Ingress queue | 3 receives, then the dead-letter queue (kept 14 days) |
| Lifecycle events | 3 retries within 24 hours, then the dead-letter queue (kept 14 days) |

## Case states

| State | Meaning | What the applicant is told |
|---|---|---|
| `RECEIVED` | Submitted, not started | `SUBMITTED` |
| `IN_PROGRESS` | Phase 1 running | `CHECKING` |
| `AWAITING_APPLICANT` | Something is needed; may resubmit | `MORE_INFORMATION_NEEDED` |
| `AWAITING_REVIEW` | With a reviewer | `IN_REVIEW` |
| `PROVISIONAL` | Account open with limits | `OPEN_WITH_LIMITS` |
| `MONITORING` | Fully decided and monitored | `OPEN` |
| `RESTRICTED` | Open, limits tightened | `OPEN_WITH_LIMITS` |
| `FROZEN` | Every transaction refused | `ON_HOLD` |
| `DECIDED` | Closed without an account | `DECLINED` |

## Data model

| Store | Key | Contents |
|---|---|---|
| `kyc90-cases` | `applicantId` + `sk` (`CASE` or `TIN`) | The case; the SSN or ITIN sits in its own `TIN` item |
| ↳ `state-index` | `state` + `createdAt` | Review queue and board |
| ↳ `phase2Pending-index` | `phase2Pending` + `provisionalDecidedAt` | Stuck Phase 2 cases |
| `kyc90-decision-history` | customer + `DECISION#<occurredAt>#<eventId>` | Append-only Phase 3 decisions |
| `kyc90-accounts` | applicant | Balance, posture, holds, recent transactions |
| `kyc90-velocity` | device or network hash + person | Expires after 24 hours |
| Evidence buckets | `<applicantId>/<documentType>-<id>` | ID documents |
| Evidence buckets | `<applicantId>/<phase>/<decisionId>.json` | Sealed decision records, with a SHA-256 checksum |

An applicant id is `APP-<Cognito sub>-<applicationId>`. The `sub` comes from the verified token, so a
caller can only create cases under their own identity.

Facts are canonical JSON on the case: `documentExtraction`, `factFaceMatch`, `factScreening`,
`factVelocity`, `factPep` and `factAdverseMedia`. Retention for each store is in [DATA.md](DATA.md).

## Compute

All Lambdas run Python 3.12.

| Function | Memory | Timeout | Role |
|---|---|---|---|
| `kyc90-tools` | 1024 MB | 30 s | Evidence tools |
| `kyc90-account-stub` | 512 MB | 10 s | Account platform |
| `kyc90-decision` | 512 MB | 10 s | Decision engine |
| `kyc90-audit-writer` | 1024 MB | 60 s | Seals decision records |
| `kyc90-review` | 512 MB | 30 s | Records reviewer decisions |
| `kyc90-review-token` | 256 MB | 30 s | Copies review task tokens to the case |
| `kyc90-api-liveness`, `-applicants`, `-review` | 512 MB | 15 s | HTTP API |
| `kyc90-api-accounts` | 256 MB | 10 s | HTTP API |
| `kyc90-api-demo` | 256 MB | 20 s | HTTP API, demo deployments only |

## Jurisdictions

The build deploys to `us-east-1` and decides **US cases only**. Gateways, keys and evidence buckets
exist for four jurisdictions, and a case for any other one goes to a reviewer. The table is the
configured design in [`infra/kyc/config.py`](../infra/kyc/config.py), not four live regional deployments.

| | Home Region | Liveness Region | Main model | Reasoning model |
|---|---|---|---|---|
| US | `us-east-1` | `us-east-1` | `us.amazon.nova-lite-v1:0` | `us.amazon.nova-2-lite-v1:0` |
| UK | `eu-west-2` | `eu-west-1` | `amazon.nova-lite-v1:0` | None that keeps data in country |
| AU | `ap-southeast-2` | `ap-southeast-5` | `apac.amazon.nova-lite-v1:0` | None that keeps data in region |
| JP | `ap-northeast-1` | `ap-northeast-1` | `apac.amazon.nova-lite-v1:0` | `jp.amazon.nova-2-lite-v1:0` |

## Observability

- Step Functions history: the console's Backstage view draws it; `make export` saves it.
- Metrics in the `KYC90/Review` (queue) and `KYC90/Phase2` (`Phase2Failed`) CloudWatch namespaces.
- API Lambda logs are kept for one month and never contain a reviewer's rationale.
- `make measure` reports p50 and p95 time to decision and token use from real cases.

## Known limitations

- Screening, PEP and adverse-media lists are synthetic. There is no real provider integration.
- The account platform is a stand-in for a core banking system.
- Only US cases are decided automatically.
- Metrics are published, but **no CloudWatch alarms are deployed**.
- `notifyCompliance` is recorded on a decision; nothing sends a notification.
- Applicants who fail the face check three times go to a reviewer; there is no other way to verify.
- Nothing unfreezes a frozen account.
- The edge-case rules cover some signals no tool supplies yet, such as credit history and
  deceased-person indicators. See [DECISION-RULES.md](DECISION-RULES.md#edge-cases).
- The console runs locally; no stack hosts it.
