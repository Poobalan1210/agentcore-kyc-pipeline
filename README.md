# KYC in 90 Seconds

[![CI](https://github.com/Poobalan1210/agentcore-kyc-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Poobalan1210/agentcore-kyc-pipeline/actions/workflows/ci.yml)

Agentic Know Your Customer (KYC) onboarding on Amazon Bedrock AgentCore, built for AWS re:Invent
2026. AI agents gather the evidence, **a deterministic rules engine makes the decision**, and a person
handles whatever the rules cannot clear. The target is a provisional account in under 90 seconds.

> **This is a demo, not a production KYC system.** All identities and watchlists in it are synthetic.

## Watch the video

[<img src="https://img.youtube.com/vi/6hBPK0ZBj_Q/maxresdefault.jpg" alt="Watch on YouTube: KYC in 90 Seconds: Real-Time Onboarding with AgentCore" width="640">](https://www.youtube.com/watch?v=6hBPK0ZBj_Q)

[KYC in 90 Seconds: Real-Time Onboarding with AgentCore](https://www.youtube.com/watch?v=6hBPK0ZBj_Q), on the AWS Events channel.

## Contents

[Video](#watch-the-video) · [Highlights](#highlights) · [How it works](#how-it-works) · [Architecture](#architecture) ·
[Technology](#technology) · [Quick start](#quick-start) · [Deploy](#deploy) ·
[Documentation](#documentation) · [Repository layout](#repository-layout) · [License](#license)

## Highlights

- **Agents explain, rules decide.** Tools record facts on the case, and the rules read only those
  facts. Nothing an agent says can change an outcome.
- **Fails closed.** A check that is missing, stale or unavailable goes to a person, never to an approval.
- **Real limits.** The account platform itself refuses transactions a provisional account may not make.
- **Continuous monitoring.** A sanctions list update re-screens every open account and freezes a
  confirmed match at once.
- **Human review.** Reviewers see the facts and a briefing, and must give a rationale. A confirmed
  match can never be approved.
- **Audit by design.** Each decision is sealed under S3 Object Lock with the versions in force.

## How it works

- An **applicant**, in a bank's app, agrees to the face check, declares their details, photographs
  their identity document, records a selfie video (it streams straight to Amazon Rekognition
  Face Liveness), checks everything and submits.
- **Phase 1** (the 90-second budget): four agents run in parallel — Documents, Identity, Fraud,
  Pre-Screen. Each calls one evidence tool through an AgentCore Gateway, authorised by Cedar.
  The tool reads its inputs from the case record and **records its result there**. The rules
  then decide on the recorded facts: open a provisional account with limits, ask for one more
  thing (step-up), send to a person, or decline. An agent cannot steer what is checked: it
  passes only the applicant id, and what it says about a result is never read by the rules.
- The account opens **at the account platform with real restrictions** (no money out, a deposit
  ceiling), and the platform itself refuses what the restrictions forbid.
- **Phase 2** (minutes later): politically exposed persons and adverse media, a re-screen if the
  sanctions list changed in the meantime, then the full decision — lift the limits, keep some, or
  freeze. A Notify agent writes the customer message, and a deterministic tipping-off guard
  replaces any message that would tell them *why*, or that says something about the account its
  state rules out or quotes figures it cannot check (D-39).
- **Phase 3** (any time after): a risk event or a **sanctions list update** re-screens open
  accounts. A confirmed match freezes the account at once and a person confirms it; a raised risk
  restricts it under a hold until a person decides; nothing restores an account without a person.
- A **reviewer** sees a briefing written from the recorded facts, the facts themselves, each
  phase's decision and the agents' words labelled as narrative, and decides with a rationale.
  Approving a possible match clears that alert for good; a confirmed match cannot be approved.

Synthetic, and labelled so on screen: the sanctions, PEP and adverse-media lists, and the demo
identity documents. Everything else is the real AWS service: the agents and models, the tool
calls, Textract and the MRZ check digits, Rekognition liveness and face comparison, Step
Functions, the audit records under Object Lock.

## Architecture

[![System architecture: the console calls an API; Step Functions runs the agents, the tools record facts, and the rules decide](docs/diagrams/architecture.svg)](docs/diagrams/architecture.svg)

Select the diagram to enlarge it, or use the [PNG](docs/diagrams/architecture.png) for slides.

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the stacks, agents, workflows, data model and limits.

## Technology

| Layer | Used here |
|---|---|
| Agents | Amazon Bedrock AgentCore harnesses and Gateways, Cedar policies, Amazon Nova models |
| Identity checks | Amazon Rekognition Face Liveness and face comparison, Amazon Textract, MRZ check digits |
| Orchestration | AWS Step Functions, Amazon SQS, Amazon EventBridge |
| Backend | Python 3.12 on AWS Lambda, Amazon API Gateway, Amazon Cognito |
| Data | Amazon DynamoDB, Amazon S3 with Object Lock, AWS KMS, Parameter Store |
| Console | React 18, TypeScript, Vite, AWS Amplify UI |
| Infrastructure and tests | AWS CDK in Python, pytest, Vitest, offline evals |

## Quick start

No AWS account is needed. With Python 3.12, Node.js 20+ and `make`:

```bash
git clone https://github.com/Poobalan1210/agentcore-kyc-pipeline.git
cd agentcore-kyc-pipeline
make install        # Python environment and pinned dependencies
make test           # the whole test suite
make evals          # every demo persona through the real tools and rules, over fake AWS services
make demo-assets    # the synthetic identity documents, into demo-assets/generated/
```

`make help` lists every command. The console needs a deployment to sign in to.

## Deploy

> **Cost and retention warning.** This creates billable AWS resources. A demo deployment locks
> evidence for one day. `DEMO_CONTROLS=false` or `EVIDENCE_LOCK=COMPLIANCE` locks it for **seven years,
> and nobody can undo that**.

```bash
npx cdk bootstrap aws://<ACCOUNT_ID>/us-east-1      # once per account
make deploy                                         # nine stacks, then the Cedar policies
```

Then follow [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) to configure and start the console.

## Documentation

| Document | What it covers |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | Stacks, agents, tools, workflows, states, data model, known limitations |
| [Decision rules](docs/DECISION-RULES.md) | Risk tiers, outcomes, thresholds, screening, edge cases |
| [API reference](docs/API.md) | Routes, access, requests, responses, errors |
| [Deployment](docs/DEPLOYMENT.md) | Prerequisites, options, environment files, checks, teardown, troubleshooting |
| [User guide](docs/USER-GUIDE.md) | Applicant, reviewer and presenter journeys, and the console |
| [Data guide](docs/DATA.md) | Datasets, storage, retention, and what must not be shared |
| [Runbook](docs/RUNBOOK.md) | Presenting the live demo and operating it |
| [Design decisions](docs/DECISIONS.md) | Why it is built this way |
| [Measurements](docs/MEASUREMENTS.md) | Figures measured against live services |
| [Security](SECURITY.md) | Controls, known gaps, reporting a problem |
| [Contributing](CONTRIBUTING.md) | Setup, checks, and where to change what |

## Repository layout

```
├── infra/            CDK app (app.py), stacks (kyc/), state machines as data (kyc/asl.py)
├── tools/            the six evidence tools; facts recorded on the case (kyctools/)
├── decision-engine/  the rules: pure functions over recorded facts
├── review/           the review handler: first writer wins, dispositions, task tokens
├── api/              HTTP handlers: liveness, intake, review, accounts, demo; the tipping-off guard
├── account-stub/     the account platform: postures, holds, transactions refused by restriction
├── audit/            the decision record, sealed under Object Lock
├── harnesses/        agent prompts
├── policies/         Cedar policy generation (stage 2)
├── frontend/         the console (apps/console) and the shared API client and components
├── demo-assets/      synthetic documents and personas
├── evals/            offline evals: real tools and rules, fake AWS services
├── scripts/          measure, export, Cedar check, demo preparation, load test
├── docs/             all documentation (index: docs/README.md)
├── .github/          CI workflow and pull request template
└── spike/            exploration scripts, not production code
```

## License

No license has been chosen yet. Until one is added, the code may be viewed but not reused.
