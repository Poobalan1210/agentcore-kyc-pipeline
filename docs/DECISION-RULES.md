# Decision rules

Every rule that decides an application. They live in [`decision-engine/`](../decision-engine) as pure
functions: no model, no network and no clock, so the same facts always give the same outcome.

## How a decision is made

1. **Read the facts** the tools recorded for this phase ([`facts.py`](../decision-engine/facts.py)).
2. **Work out the risk tier.** First matching rule wins ([`tiering.py`](../decision-engine/tiering.py)).
3. **Check the edge cases.** All are evaluated ([`edge_cases.py`](../decision-engine/edge_cases.py)).
4. **Choose the outcome.** The most cautious wins: reject, then review, then step-up, then approve
   ([`outcomes.py`](../decision-engine/outcomes.py)).

Each decision records the rule that fired, its inputs, and the thresholds and configuration version
in force, so it stays explainable after a threshold changes.

### When a fact cannot be used

| Fact status | Meaning | Effect |
|---|---|---|
| `ABSENT` | The tool never recorded it | Reviewer |
| `STALE` | Recorded before this phase began (5 s tolerance) | Reviewer |
| `UNAVAILABLE` | The check did not run | Reviewer |
| `LIST_OUTDATED` | Screened against a superseded list | Reviewer; Phase 2 re-screens first |
| `INVALID` | The document or image cannot be used | Applicant is asked for a replacement |
| `NOT_ESTABLISHED` | Velocity only: no device or network was captured | Recorded, and the case continues |

## Risk tiers

### Phase 1

| Order | Condition | Tier |
|---|---|---|
| 1 | A confirmed screening match | `PROHIBITED` |
| 2 | A probable or possible match no reviewer has cleared | `HIGH` |
| 3 | Document confidence below 0.8 | `HIGH` |
| 4 | Velocity critical: 5 people on one device, or 10 on one network, in 24 hours | `HIGH` |
| 5 | High-risk nationality | `MEDIUM` |
| 6 | Otherwise | `LOW` |

### Phases 2 and 3

| Order | Condition | Tier |
|---|---|---|
| 1 | A confirmed screening match | `PROHIBITED` |
| 2 | The applicant is a politically exposed person | `HIGH` |
| 3 | An associate of one | `HIGH` |
| 4 | Adverse media of high severity or above | `HIGH` |
| 5 | A probable or possible match not cleared | `HIGH` |
| 6 | Document confidence below 0.8 | `MEDIUM` |
| 7 | Velocity critical | `MEDIUM` |
| 8 | High-risk nationality | `MEDIUM` |
| 9 | Otherwise | `LOW` |

Weak documents and velocity count for less in Phase 2 because stronger evidence is available by then.

## Outcomes

| Phase | Outcome | When | Effect on the account |
|---|---|---|---|
| 1 | `PROVISIONAL_APPROVE_RESTRICTED` | `LOW` or `MEDIUM`, nothing outstanding | Opens as `PROVISIONAL` |
| 1 | `STEP_UP` | The applicant can fix it | None yet |
| 1 | `MANUAL_REVIEW` | `HIGH`, or a check without a usable result | None yet |
| 1 | `REJECT` | `PROHIBITED`, or a deceased-person indicator | None |
| 2 | `FULL_APPROVE_STANDARD` | `LOW` | `STANDARD`; review yearly |
| 2 | `FULL_APPROVE_ENHANCED_MONITORING` | `MEDIUM` | `ENHANCED`; review every 6 months |
| 2 | `RESTRICT_FURTHER` | An item is permanently unusable | `TIGHTENED` |
| 2 | `MANUAL_REVIEW` | `HIGH`, or a check without a usable result | Unchanged |
| 2 | `REJECT` | `PROHIBITED` | Frozen |
| 3 | `FREEZE` | A critical event, or `PROHIBITED` | Frozen now, reviewed after |
| 3 | `RISK_INCREASED_REVIEW` | Tier rose to `HIGH`, or a new uncleared match | Restricted under a hold, reviewed |
| 3 | `RISK_INCREASED_RESTRICT` | Tier rose to `MEDIUM` | Limits re-applied |
| 3 | `RISK_UNCHANGED` | Tier did not rise | Unchanged |
| 3 | `SYSTEM_ERROR` | The re-screen could not finish | Reviewed |

Review intervals are computed and recorded; scheduled re-checks are not active in this build.

## Account postures

| Posture | Money out | Deposits | Product upgrades |
|---|---|---|---|
| `STANDARD` | Allowed | Allowed | Allowed |
| `ENHANCED` | Allowed | Up to the ceiling | Blocked |
| `PROVISIONAL` | Blocked | Up to the ceiling | Blocked |
| `TIGHTENED` | Blocked | Blocked | Blocked |
| Frozen | Blocked | Blocked | Blocked |

"Money out" is domestic and international transfers, third-party payments and cash. The ceiling is
2,000 in total deposits (`PROVISIONAL_DEPOSIT_CEILING`). A **hold** placed by Phase 3 stops any other
decision from loosening the account until a reviewer clears that event.

## Screening classification

Plain code in [`matching.py`](../tools/kyctools/matching.py), not a model. It compares whole name
tokens, so transliteration, accents and word order are handled. Overlap below 60% is not an alert.

| Classification | Condition |
|---|---|
| `CONFIRMED` | Equivalent names **and** the same date of birth |
| `PROBABLE` | Same date of birth with partly matching names, or strong name overlap and the same country with a birth date missing |
| `POSSIBLE` | Names overlap, and nothing confirms or excludes the match |
| `NO_MATCH` | Both dates of birth are known and differ. Kept on record as an exclusion, with the reason |

A name alone never confirms a match.

## Face match and document checks

| Condition | Result |
|---|---|
| Face does not match the selfie | Review (`FACE_MISMATCH`), never an automatic rejection |
| No face found on the document | Step-up (`NO_FACE_ON_DOCUMENT`) |
| Portrait or selfie frame unreadable | Step-up (`FACE_IMAGE_UNREADABLE`) |
| No usable document | Step-up |
| Liveness not passed | Step-up; a third failure goes to a reviewer |

Document confidence comes from the MRZ check digits, not from a model's opinion.

## Edge cases

| Case | Result |
|---|---|
| Document expired | Step-up |
| Issuing country other than USA, GBR, AUS or JPN | Review |
| Photograph of a screen | Step-up |
| Document quality below 0.8 | Step-up, naming the defect |
| Applicant under 18 | Review; no account opens |
| Dual nationality | Apply the stricter jurisdiction, and record both |
| Passport, address and IP countries all differ | Recorded as a risk signal |
| Thin credit file | Step-up for other evidence |
| Deceased-person indicator | Reject |
| 3 or more identity attributes shared with another case | Review both cases |
| Abandoned midway | Case stays resumable |
| Liveness failed 3 times | Review; no lockout |
| Simultaneous duplicate submission | One is kept |
| Reviewer opens a decided case | Existing decision shown, a second blocked |
| Resubmission after a final decision | Linked to the earlier case |

The table is fully implemented and tested, but a rule fires only when its signal is known. This build
has no source for some of them, such as credit history and deceased-person records.

## What a reviewer may do

| Phase | Approve | Reject | Ask for more |
|---|---|---|---|
| 1 | Opens the limited account | Declines | Returns it to the applicant |
| 2 | Lifts to `ENHANCED` | Freezes | Tightens the limits |
| 3 | Restores the earlier posture and releases the hold | Keeps it frozen, or freezes it | Not available |

A rationale is always required. Approving clears probable and possible matches so later screenings do
not raise them again. **A confirmed match or a `PROHIBITED` tier can never be approved.**

## Changing a rule

Thresholds are in [`decision-engine/config.py`](../decision-engine/config.py). Change the value, bump
`CONFIG_VERSION`, and run `make test` and `make evals`. The high-risk nationalities are Iran, North
Korea and Myanmar (FATF call for action, 19 June 2026) and stand in for an institution's own list.
