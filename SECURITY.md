# Security

This is a **demonstration**, not a production KYC system. Do not process real customers with it.

## Reporting a problem

Please do not open a public issue for a vulnerability. Use **Security → Report a vulnerability** on
the GitHub repository if it is enabled; otherwise contact the repository owner privately through
GitHub. Never include real identity documents, credentials or account ids.

## Controls in place

| Area | Control |
|---|---|
| Sign-in | Cognito user pool. Every API route needs a valid token |
| Authorisation | Checked in each handler from verified claims: case ownership, or exact `reviewers` / `presenters` membership |
| Browser credentials | One permission only: `rekognition:StartFaceLivenessSession` |
| Agent permissions | Cedar at the AgentCore Gateway: one permit per agent and tool, everything else denied, plus prompt-attack and content filters |
| Prompt injection | Tools take their inputs from the case record, thresholds are fixed in code, and the rules never read agent text |
| Encryption | Customer-managed KMS keys: one per jurisdiction, one for traces, one for the case store |
| Evidence | S3 Object Lock and SHA-256 checksums |
| Biometrics | Face frames deleted by a 24-hour lifecycle rule |
| Device and network | Stored only as keyed hashes that expire after 24 hours |
| Tax id | Kept apart from the case; only the last four digits are ever returned |
| Tipping off | Every customer message passes a deterministic guard |

## Know this before you deploy

- **Cedar starts in `LOG_ONLY`: it logs but does not block.** Follow
  [the runbook](docs/RUNBOOK.md#5-switching-cedar-from-log_only-to-enforce) to enforce it.
- **Demo controls are on by default**, and a presenter can freeze any open account. Deploy with
  `DEMO_CONTROLS=false` for anything else. That also locks evidence for **seven years**.
- **Anyone who can reach the user pool can sign up** as an applicant. MFA is not required.
  Reviewer and presenter groups are only granted by hand.
- The API allows requests from any origin (CORS `*`); access rests on the token.
- No CloudWatch alarms or web application firewall are deployed.
- Amazon Rekognition may keep face images outside your buckets. See D-14 in
  [docs/DECISIONS.md](docs/DECISIONS.md), and get written consent from anyone you record.

What must never be committed or shared is listed in [docs/DATA.md](docs/DATA.md).
