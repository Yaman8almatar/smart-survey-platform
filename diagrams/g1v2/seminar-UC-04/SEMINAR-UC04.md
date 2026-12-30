# Seminar pack: UC-04 Answer survey (prepared 2026-12-12, D-388)

```
Purpose: the one case the supervisor asked for at the seminar (12 Dec 2026): its use case description, one
  sequence diagram and one activity diagram. Kept for later; no slides built yet.
Source of truth: develop b4510da (code); report draft 3, Table of UC-04 (description).
Figures in this folder: uc04-seq-submit1.png (design-level sequence diagram, part 1 of 6),
  uc04-activity-answer.png (activity diagram). The other five sequence parts are in ../seq.
```

## 1. Use case description (slide version)

Use case: UC-04 Answer survey (draft and resume, entry by invitation link)
Primary actor: Respondent. Level: user goal.
Requirements: FR-01, FR-04, FR-05, FR-06, FR-09, FR-10, FR-11, FR-16, FR-17.
Precondition: the respondent is logged in with a complete profile, and the survey is on their list or they opened
an invitation link to it.

Main success scenario:
1. The respondent opens a survey.
2. The system checks that the survey is open, the respondent is eligible and has not answered it, and returns the
   questions in order (the respondent's own order when shuffling is on).
3. The system saves an empty draft as the start mark.
4. The respondent answers a question and moves on; the app counts the active time.
5. The system saves the draft with the answers and the timings.
6. Steps 4 and 5 repeat until the last question.
7. The respondent reviews the answers and sends them.
8. In one transaction the system stores the response, its answers and ticked options, the quality evidence and
   the profile snapshot, queues each open answer for sentiment analysis, and deletes the draft.
9. The app shows the sent screen.

Key extensions (full list in the report table):
- 1a Entry by invitation link: the token survives log-in or registration; an unknown token ends the case.
- 2a Paused, closed, not open yet, already answered or another group: the app shows the reason; the case ends.
- 3a A draft exists: Continue or Start over.
- 4a A required question has no answer: "Choose an answer to continue."
- 5a The respondent leaves: the draft is kept.
- 8a The survey reached its limit meanwhile: "This survey has closed."; 8b this response reaches the limit: the
  survey closes.

Postcondition: one response with its answers, selections, evidence and snapshot; open answers PENDING; no draft.

## 2. Which sequence diagram kind this is

The supervisor named two kinds. Ours are design-level sequence diagrams: each lifeline is one software object of
the built system (screen, client repository, API view, service, repository, Django ORM, PostgreSQL), and each
message is a real call or HTTP request read from the code. The other kind, the analysis-level system sequence
diagram (Larman), draws the actor and the system as one black box with system events only.

## 3. Talking points (about 2 minutes)

- Part 1 is the whole send from the respondent's tap to the sent screen; every box marked `ref` is drawn as its own
  diagram (parts 2 to 6), so no lifeline ever merges two objects.
- The `critical` fragment is the database transaction: response, answers, evidence, PENDING sentiment rows and the
  draft deletion are stored together or not at all.
- The `break` fragments are the refusals, each with its HTTP status: 400, 403, 404, 409.
- The activity diagram shows the same case as the respondent experiences it: the answer loop with the draft saved
  after each answer, then the server's accept or refuse.
