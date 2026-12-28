# Deployment guide

From an AWS account to a running console. To try the code without AWS, use the
[quick start](../README.md#quick-start) instead.

## Prerequisites

- An AWS account with Bedrock Nova model access, AWS CLI credentials for it
- Node.js 20+ (CDK and the console), Python 3.12 (backend and infra), `make` and Git
- A webcam, for the live face check
- **Read the cost and Object Lock warning under [Deploy your own copy](#deploy-your-own-copy) first.**

## Run against an existing deployment

```bash
cd frontend && npm ci
cp apps/console/.env.local.example apps/console/.env.local    # fill in from the stack outputs
npm run dev                                                   # http://localhost:5173
```

Group membership is granted by hand, never by sign-up:
`scripts/prepare_demo.py users --user-pool-id ... --presenter you@example.com --reviewer you@example.com --apply`.
Sign out and in again after a group change, so the new group is in the token.

## Deploy your own copy

**Cost and risk:** real, billable resources — AgentCore harnesses and model inference, Step
Functions, Lambda, DynamoDB, S3, Textract, Rekognition. The evidence buckets always have Object
Lock enabled; what it holds depends on the deployment (D-35). **A demo deployment (the default)
locks evidence and decision records in GOVERNANCE mode for one day**, because its documents carry
the presenter's real face: a delete is refused, an administrator can bypass that, and after a day
anyone can delete. **`DEMO_CONTROLS=false` (or `EVIDENCE_LOCK=COMPLIANCE`) locks in COMPLIANCE
mode for seven years: nobody, root included, can delete what is written.** `make destroy`
removes the rest, except what is retained by policy: the evidence and access-log buckets, the case table (deletion
protection on), the decision-history table and the KMS keys.

```bash
aws configure
npx cdk bootstrap aws://<ACCOUNT_ID>/us-east-1        # once per account and Region
make install                                         # venv + pinned Python dependencies
make test                                            # the whole suite, before anything exists
make evals                                           # offline: every persona's outcome
make deploy                                          # stage 1 (nine stacks), then Cedar
make demo-assets                                     # synthetic documents (add presenter photos first)
make frontend                                        # npm ci + build the console
make preflight                                       # read-only: is the account ready?
```

Context flags (`cdk deploy -c ...`, or `ENFORCEMENT=...` / `DEMO_CONTROLS=...` for `make deploy`):

| Flag | Default | Meaning |
|---|---|---|
| `policyEnforcement` | `LOG_ONLY` | Cedar evaluates and logs; switch to `ENFORCE` only after `make check-policies` exits 0. Use `make deploy ENFORCEMENT=ENFORCE`: a bare `cdk deploy -c` moves the Gateways but not the policies |
| `demoControls` | `true` | The `/demo/*` routes behind the console's All cases and Demo controls |
| `evidenceLock` | `DEMO` with demo controls, else `COMPLIANCE` | `DEMO`: GOVERNANCE for one day. `COMPLIANCE`: seven years, irreversible per object. Applies to what is written after the change |
| `livenessChallenge` | `FaceMovementChallenge` with demo controls, else `FaceMovementAndLightChallenge` | The Face Liveness challenge (D-36). Movement only: no flashing colours, a few seconds quicker. Movement and light: AWS's recommended default for the highest accuracy. `make deploy LIVENESS_CHALLENGE=...` |
| `provisionedConcurrency` | `0` | Provisioned concurrency on the tools Lambda's `live` alias; measure first (`make measure`) |

Change one thing and redeploy only its stack: `npx cdk diff <Stack>` then `npx cdk deploy <Stack>`
from `infra/` (for example, `infra/kyc/asl.py` is `KycOrchestration` and `KycLifecycle`).

## Environment files

| File | Variables |
|---|---|
| `frontend/apps/console/.env.local` | `VITE_USER_POOL_ID`, `VITE_USER_POOL_CLIENT_ID`, `VITE_IDENTITY_POOL_ID`, `VITE_API_BASE_URL` (the `KycApi` `ApiUrl`, no trailing slash) |

They are public client identifiers rather than secrets, but they point at one account: share
them with people you trust to use it, and never commit a filled-in `.env.local`.

## Checking it works

| Command | Needs AWS | What it shows |
|---|---|---|
| `make test` | no | the whole suite, including the synthesised templates and the state machine graphs |
| `cd frontend && npm test` | no | the console's unit tests (`npm run lint` for the linter) |
| `make evals` | no | each persona's outcome through the real tools and rules, 1,000 identical replays, narrative-proofing, fail-closed checks |
| `make preflight` | read-only | stacks, demo controls, console groups, where each persona stands |
| `make measure` | read-only | p50/p95 time to decision and model usage from real cases |
| `make export` | read-only | the last day's executions, state by state |
| `make check-policies` | read-only | whether Cedar can move to ENFORCE |
| `scripts/loadtest.py` | **writes** | many real Phase 1 runs from one rehearsal; dry run unless `--apply` |

## Tear down

```bash
make destroy
```

This removes the Cedar policies, then the nine stacks. The evidence and access-log
buckets, the case and decision-history tables, and the KMS keys are retained on purpose. Delete them by hand once their retention has passed;
turn off the case table's deletion protection first. Objects written under
`EVIDENCE_LOCK=COMPLIANCE` cannot be deleted by anyone for seven years, and neither can their buckets.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Stage 2 says `run 'make stage1' first` | `infra/cdk-outputs.json` is missing | Run `make stage1`, or `make deploy` for both |
| `VITE_API_BASE_URL is not configured` in the console | No `.env.local` | See [Environment files](#environment-files) |
| Backstage, Review queue or Demo controls is unavailable | The account is not in the group, or the token predates the change | Add the group, then sign out and in |
| `/demo/*` answers 404 | Deployed with `DEMO_CONTROLS=false` | Expected; redeploy with the default to bring them back |
| Every case goes to a reviewer after a deploy | Cedar `ENFORCE` is denying tool calls | `make deploy ENFORCEMENT=LOG_ONLY`, then `make check-policies` |
| Every case goes to a reviewer with *evidence unavailable* | A demo fault is still set, or Bedrock model access is missing | Demo controls → Reset; check model access |

Problems during a live show are in the [runbook](RUNBOOK.md).
