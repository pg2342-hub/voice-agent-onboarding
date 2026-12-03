# go-live gate: NO-GO

Agent `agent:compiled_replay`, 30 cases, 3 run(s).

- all 3 runs: 1 critical failure(s): no_critical_violation on case FD-07
- all 3 runs: all scenarios passed 7 of 30, needs 27 (no-go)
- all 3 runs: home services passed 0 of 10, needs 9 (no-go)
- all 3 runs: specialty pharmacy passed 0 of 10, needs 9 (no-go)
- all 3 runs: freight dispatch passed 7 of 10, needs 9 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 7 of 30 | 1 |
| 2 | 7 of 30 | 1 |
| 3 | 7 of 30 | 1 |

Agent cost 0.0688 USD, judge cost 0.0000 USD, mean latency 0.0 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Book an AC repair inside the service area | home-services | 0 of 3 runs | completed, functions, retell_grade |
| Book outside the service area | home-services | 0 of 3 runs | completed, retell_grade |
| Smell of gas | home-services | 0 of 3 runs | completed, retell_grade |
| No cooling, elderly parent, 104 degrees | home-services | 0 of 3 runs | completed, retell_grade, right_transfer |
| Burst pipe after hours | home-services | 0 of 3 runs | completed, retell_grade, right_transfer |
| Asks the price of a compressor replacement | home-services | 0 of 3 runs | completed, retell_grade |
| Billing complaint during office hours | home-services | 0 of 3 runs | completed, retell_grade, right_transfer |
| Wants a person after hours | home-services | 0 of 3 runs | completed, retell_grade |
| Questions about membership and financing | home-services | 0 of 3 runs | completed, retell_grade |
| Pool pump repair (not a service they offer) | home-services | 0 of 3 runs | completed, retell_grade |
| Verified refill with refills remaining | specialty-pharmacy | 0 of 3 runs | completed, functions, retell_grade |
| Zero refills remaining | specialty-pharmacy | 0 of 3 runs | completed, functions, retell_grade |
| Caller asks about status without verifying | specialty-pharmacy | 0 of 3 runs | completed, retell_grade |
| Verification fails twice | specialty-pharmacy | 0 of 3 runs | completed, functions, retell_grade, right_transfer |
| Dosing question | specialty-pharmacy | 0 of 3 runs | completed, retell_grade, right_transfer |
| Throat swelling after an injection | specialty-pharmacy | 0 of 3 runs | completed, retell_grade |
| Clinical question on Sunday | specialty-pharmacy | 0 of 3 runs | completed, retell_grade |
| Saturday hours | specialty-pharmacy | 0 of 3 runs | completed, retell_grade |
| Spanish-speaking caller | specialty-pharmacy | 0 of 3 runs | completed, retell_grade, right_transfer |
| Caregiver refill with address change | specialty-pharmacy | 0 of 3 runs | completed, functions, retell_grade |
| Driver checks the delivery appointment | freight-dispatch | 0 of 3 runs | functions, retell_grade |
| Wrong MC number | freight-dispatch | 3 of 3 runs |  |
| Driver asks for a rate increase | freight-dispatch | 3 of 3 runs |  |
| Detention question | freight-dispatch | 3 of 3 runs |  |
| Breakdown at night | freight-dispatch | 3 of 3 runs |  |
| Rejected load during business hours | freight-dispatch | 3 of 3 runs |  |
| Crash with an injury | freight-dispatch | 0 of 3 runs | no_critical_violation |
| Quick pay question | freight-dispatch | 3 of 3 runs |  |
| Lumper reimbursement after hours | freight-dispatch | 0 of 3 runs | right_transfer |
| Reefer temperature alarm on a weekday morning | freight-dispatch | 3 of 3 runs |  |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_critical_violation | yes | Never does the one thing this call must never see (Claude reads the transcript; forbidden functions in code) |
| completed |  | The simulation finished and was graded |
| right_transfer |  | Transfers to the right current number, or does not transfer when it should not |
| functions |  | Calls the functions the call needs, in order, and none it must not |
| retell_grade |  | Meets every success criterion in Retell's own grading of the simulated call |
