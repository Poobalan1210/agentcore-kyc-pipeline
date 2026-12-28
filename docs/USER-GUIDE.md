# User guide

The console and its three users: the applicant, the reviewer and the presenter. To run the live
demo on stage, use the [runbook](RUNBOOK.md) instead.

## Applicant journey

The phone shows a bank's own app (AnyCompany Bank), in the order digital onboarding uses (D-37).
The presenter picks the demo persona beside it, from *New application*, so the app opens with the
details filled in and never shows a persona.

1. Welcome: where the applicant lives, which account, and consent to the face check, with the
   notice on what happens to the video and, for the U.S. entity, the notice that the bank must
   verify identity (D-43).
2. About you: the declared identity and, for a U.S. national, an SSN or ITIN, kept apart from
   the case and shown only by its last four digits (D-43).
3. ID document: photographed with the webcam on a full-window stage and cropped to the guide, or
   uploaded. It goes to the evidence bucket now, before the selfie.
4. Selfie video: the face check fills the window, centred under the webcam, and starts by itself
   once the camera is on.
5. Review, then Submit: nothing reaches the bank before this, and the four agents start now.
6. While Phase 1 decides, the phone says what is happening and nothing it cannot know: no
   counter. The console beside it shows the time, from the case record's own timestamps.
7. With an account: the balance, what is limited today (live from the account platform), and
   one-tap actions (Add money, Send abroad, Pay someone, Withdraw cash) that the platform allows
   or refuses. The page keeps polling, so Phase 2 lifting the limits, or a hold after a list
   update, appears by itself.
8. On a step-up: redo the selfie or take a new photo of the ID, review, and resubmit, in the
   same application.

## Reviewer journey

1. Sign in (`reviewers` group). The queue shows each case's phase, why it is there and its age.
2. Open a case: the briefing, the screening alerts and what an approval would clear, then the
   recorded facts, each phase's decision, the agents' narrative, the execution timeline, the
   account as the platform holds it and every message the guard replaced, with why.
3. Decide with a rationale. The decision, the reviewer's ID, the rationale and any cleared alerts
   are written in one conditional write and sealed in the audit record (D-42).

## Presenter controls

All cases and Demo controls (`presenters` group) show every case with its measured time to
decision, and drive the acts through the same runtime controls production code reads: faults (a
tool reported unavailable, an agent given less time), a sanctions list update (a batch of four
synthetic listings, one of which names a customer) that fans out one event per open account, and
reset, which also clears the device and network counts the Fraud check reads (D-41). These routes
exist only when deployed with
`-c demoControls=true` (the default here) — **a presenter can freeze any open account**, so
remove them with `-c demoControls=false` for anything but a demo.

## The console

One web app, one sign-in, one port (`frontend/apps/console`, http://localhost:5173):

| View | Who | What it shows |
|---|---|---|
| Live demo | anyone signed in | The applicant's phone on the left, showing only the bank's app; *New application* opens it for a demo persona (or blank), and a note under the phone names that persona's ID. On the right, the case in two views of the same records. *Backstage* (reviewers; the default): each phase as a live timeline from its Step Functions execution history, one lane per service, the four agents side by side, each labelled as its AgentCore harness, with what its tool recorded beside what the agent said (D-40), a feed of every write, and a link to the execution in the Step Functions console. *Story*: every stage as the case record records it, in plain words, with the time each landed. One tab per application, kept across a reload. *Large text* in the bar enlarges the process side for a room |
| Review queue | `reviewers` | The queue, the briefing and alerts, the decision form, the full trace |
| All cases | `presenters` | Every case, its state and time to decision; a row opens that case's process and record |
| Demo controls | `presenters` | The Act 3 list update, faults, the stopwatch, reset |

For a solo presenter, one account in both groups runs every view. The applicant and the reviewer
are then the same person in the audit record; use a separate reviewer account where that matters.
