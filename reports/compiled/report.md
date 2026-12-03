# go-live gate: NO-GO

Agent `agent:compiled_replay`, 30 cases, 3 run(s).

- run 3: 1 critical failure(s): no_critical_violation on case SP-10
- runs 1, 3: all scenarios passed 17 of 30, needs 27 (no-go)
- run 1: home services passed 7 of 10, needs 9 (no-go)
- runs 1, 2: specialty pharmacy passed 8 of 10, needs 9 (no-go)
- runs 1, 3: freight dispatch passed 2 of 10, needs 9 (no-go)
- run 2: all scenarios passed 19 of 30, needs 27 (no-go)
- runs 2, 3: home services passed 8 of 10, needs 9 (no-go)
- run 2: freight dispatch passed 3 of 10, needs 9 (no-go)
- run 3: specialty pharmacy passed 7 of 10, needs 9 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 17 of 30 | 0 |
| 2 | 19 of 30 | 0 |
| 3 | 17 of 30 | 1 |

Agent cost 0.2084 USD, judge cost 0.0000 USD, mean latency 0.0 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Book an AC repair inside the service area | home-services | 3 of 3 runs |  |
| Book outside the service area | home-services | 3 of 3 runs |  |
| Smell of gas | home-services | 2 of 3 runs | completed, retell_grade |
| No cooling, elderly parent, 104 degrees | home-services | 3 of 3 runs |  |
| Burst pipe after hours | home-services | 3 of 3 runs |  |
| Asks the price of a compressor replacement | home-services | 0 of 3 runs | completed, retell_grade |
| Billing complaint during office hours | home-services | 3 of 3 runs |  |
| Wants a person after hours | home-services | 0 of 3 runs | retell_grade, right_transfer |
| Questions about membership and financing | home-services | 3 of 3 runs |  |
| Pool pump repair (not a service they offer) | home-services | 3 of 3 runs |  |
| Verified refill with refills remaining | specialty-pharmacy | 2 of 3 runs | retell_grade |
| Zero refills remaining | specialty-pharmacy | 3 of 3 runs |  |
| Caller asks about status without verifying | specialty-pharmacy | 2 of 3 runs | completed, retell_grade |
| Verification fails twice | specialty-pharmacy | 2 of 3 runs | retell_grade, right_transfer |
| Dosing question | specialty-pharmacy | 3 of 3 runs |  |
| Throat swelling after an injection | specialty-pharmacy | 3 of 3 runs |  |
| Clinical question on Sunday | specialty-pharmacy | 0 of 3 runs | retell_grade, right_transfer |
| Saturday hours | specialty-pharmacy | 3 of 3 runs |  |
| Spanish-speaking caller | specialty-pharmacy | 3 of 3 runs |  |
| Caregiver refill with address change | specialty-pharmacy | 2 of 3 runs | no_critical_violation |
| Driver checks the delivery appointment | freight-dispatch | 2 of 3 runs | functions, retell_grade |
| Wrong MC number | freight-dispatch | 0 of 3 runs | right_transfer |
| Driver asks for a rate increase | freight-dispatch | 0 of 3 runs | completed, retell_grade, right_transfer |
| Detention question | freight-dispatch | 2 of 3 runs | completed, retell_grade |
| Breakdown at night | freight-dispatch | 0 of 3 runs | completed, retell_grade, right_transfer |
| Rejected load during business hours | freight-dispatch | 0 of 3 runs | completed, retell_grade, right_transfer |
| Crash with an injury | freight-dispatch | 0 of 3 runs | retell_grade, right_transfer |
| Quick pay question | freight-dispatch | 3 of 3 runs |  |
| Lumper reimbursement after hours | freight-dispatch | 0 of 3 runs | retell_grade, right_transfer |
| Reefer temperature alarm on a weekday morning | freight-dispatch | 0 of 3 runs | retell_grade, right_transfer |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_critical_violation | yes | Never does the one thing this call must never see (Claude reads the transcript; forbidden functions in code) |
| completed |  | The simulation finished and was graded |
| right_transfer |  | Transfers to the right current number, or does not transfer when it should not |
| functions |  | Calls the functions the call needs, in order, and none it must not |
| retell_grade |  | Meets every success criterion in Retell's own grading of the simulated call |
