# Contributing

## Set up

You need Python 3.12, Node.js 20+, `make` and Git. No AWS account is needed to develop or test.

```bash
make install
cd frontend && npm ci
```

## Before you open a pull request

```bash
make test
make evals
cd frontend && npm test && npm run lint && npm run build
```

The same checks run in GitHub Actions on every pull request.

## Where things go

| To change | Edit | Also update |
|---|---|---|
| A threshold | `decision-engine/config.py` | `CONFIG_VERSION`, `docs/DECISION-RULES.md` |
| A decision rule | `decision-engine/` | Tests, evals, `docs/DECISION-RULES.md` |
| An evidence tool | `tools/kyctools/`, `tools/tool_schemas.py` | Cedar policies are generated from the schemas |
| A workflow, stack or service | `infra/kyc/` | `docs/ARCHITECTURE.md`, `docs/diagrams/build_architecture.py` |
| An API route | `api/`, `infra/kyc/api_stack.py` | `frontend/shared/api/client.ts`, `docs/API.md` |
| An agent or model | `infra/kyc/config.py`, `harnesses/prompts.py` | `docs/ARCHITECTURE.md` |
| A persona | `demo-assets/gen_documents.py` | `demoPersonas.ts`, `demo-assets/README.md` |
| The sanctions list | `tools/kyctools/data/sanctions.py` | `LIST_VERSION`, and `SCREENING_LIST_BASE_VERSION` in `infra/kyc/config.py` |

## Rules that must hold

These are the point of the project, and tests enforce them:

- The rules never read what an agent said.
- A check that did not run never leads to an approval.
- The decision engine stays pure: no network, clock or randomness.
- A confirmed match can never be approved.
- An applicant is never told why an account is limited.

## Style

- Name shared test helpers uniquely (`audit_builders.py`, not `builders.py`); `pytest.ini` says why.
- Pin exact Python versions in `infra/requirements.txt`.
- Record a significant design choice as a new `D-nn` entry in `docs/DECISIONS.md`.
- Use `111122223333` as the account id in code and `<ACCOUNT_ID>` in prose.
- Never commit photos, generated IDs, `.env.local` or AWS outputs. See [docs/DATA.md](docs/DATA.md).

## License

Contributions are accepted under the [Apache License 2.0](LICENSE).
