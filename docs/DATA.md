# Data guide

What data this project uses, where each piece lives, and what must never leave your machine.

**No real customer data is in this repository.** The names, dates, document numbers, addresses,
sanctions entries, politically exposed persons and news items are all invented. The one real
thing a demo adds is **your own face**: the portrait you drop into `demo-assets/photos/`, and the
selfie video you record in the browser.

## 1. Data in the repository (synthetic)

| Data | File | What is in it |
|---|---|---|
| Sanctions list | [`tools/kyctools/data/sanctions.py`](../tools/kyctools/data/sanctions.py) (`ALL_ENTRIES`) | 12 invented listings, `SYN-0001` to `SYN-0006` and `SYN-0101` to `SYN-0106`: exact matches, spelling variants and near-collisions |
| Namesakes | same file (`NAMESAKE_APPLICANTS`) | 7 applicants who resemble a listing but are different people, to test false positives |
| Politically exposed persons | same file (`PEP_ENTRIES`) | 5 entries |
| Adverse media | same file (`MEDIA_ARTICLES`) | 5 invented articles |
| Country codes | [`tools/kyctools/data/countries.py`](../tools/kyctools/data/countries.py) | Reference data for matching and the MRZ |
| Demo personas | [`demo-assets/gen_documents.py`](../demo-assets/gen_documents.py) (`DEMO_IDENTITIES`) | 7 people: four US, one each UK, AU and JP. What each one demonstrates is in [`demo-assets/README.md`](../demo-assets/README.md) |
| Act 3 list update | same file (`ACT3_BATCH`) | 4 listings, `SYN-0901` to `SYN-0904`; the first names a customer |
| Personas in the console | [`demoPersonas.ts`](../frontend/apps/console/src/applicant/demoPersonas.ts) | The same people, to fill in the form |

The personas and the Act 3 update are written twice, once in Python and once in TypeScript. Change
both: the tests in `demo-assets/tests/` fail if they differ. If you change the sanctions list, bump
`LIST_VERSION` too, because every screening result records the version it was made against.

## 2. Data generated on your machine (gitignored)

| Path | What | Made by |
|---|---|---|
| `demo-assets/photos/*.jpg`, `*.jpeg` | **Real faces**, printed on the demo documents | You ([how to name them](../demo-assets/photos/README.md)) |
| `demo-assets/generated/` | The demo identity documents, PDF and JPEG, **carrying those faces** | `make demo-assets` |
| `frontend/apps/console/.env.local` | Your deployment's Cognito and API identifiers | You, from the stack outputs |
| `infra/cdk-outputs.json`, `infra/verify_*.json`, `policies/generated/` | ARNs and account ids | `make deploy`, the `verify_*.py` scripts |
| `infra/cdk.out/`, `infra/.build/` | Synthesised templates and staged Lambda code | `make test`, `make synth`, `make deploy` |
| `exports/` | Real execution histories and case ids | `make export` |

A fresh clone has none of these. Documents generated without a photo have an empty portrait, which
is fine for the tests and fails the face match in a live run.

## 3. Data in the AWS account

Created by `make deploy`. `<acct>` is the account id.

| Where | What | How long it stays |
|---|---|---|
| DynamoDB `kyc90-cases` | One `CASE` item per application (declared details, recorded facts, decisions) and, for a US applicant, a separate `TIN` item with the SSN or ITIN | Until deleted. The table is retained and deletion-protected |
| DynamoDB `kyc90-accounts` | Synthetic accounts, their limits and holds | Until deleted, or `make destroy` |
| DynamoDB `kyc90-decision-history` | Phase 3 decisions | Until deleted. The table is retained |
| DynamoDB `kyc90-velocity` | Keyed hashes of device and network, never the IP address | 24 hours (TTL) |
| S3 `kyc90-evidence-<us\|uk\|au\|jp>-<acct>` | ID documents and sealed decision records | Object Lock: 1 day on a demo deployment, **7 years and undeletable** with `EVIDENCE_LOCK=COMPLIANCE` or `DEMO_CONTROLS=false` |
| S3 `kyc90-demo-biometric-<acct>` | Frames from the face check | About 24 hours (lifecycle rule) |
| Parameter Store `/kyc90/demo/faults`, `/kyc90/screening/list-overlay` | Demo faults and the published list update | Until *Reset demo controls* |

Amazon Rekognition may keep face check images on its own side, outside these buckets. Read D-14 in
[`DECISIONS.md`](DECISIONS.md) before you record anyone's face, and get their written consent.
Enter only invented SSNs or ITINs in a demo.

## 4. Before you share anything

- **Share the repository, not the folder.** Send the GitHub link, or make an archive of the
  committed files only:

  ```bash
  git archive --format=zip -o ../kyc-agentcore.zip HEAD
  ```

  A zip of the working folder would include the photos, the generated IDs, `.env.local` and, if
  you record demo videos, a browser profile that is signed in.
- Run `git status` before you commit. Never use `git add -f` on anything in section 2.
- Keep account ids out of code and docs: use `111122223333` in code and `<ACCOUNT_ID>` in prose.
- Blur faces and email addresses in screenshots and recordings unless the person agreed.
