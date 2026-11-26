# How many moves does a match-3 level need?

On the same 48 starting boards, a bot that picked a move for its immediate payoff won 41 times. A bot that picked a legal move at random won 11. Both had 13 moves to collect 16 tiles of one color and 12 of another. Both could see the board and activate earned power-ups. Future refill tiles stayed hidden.

| Bot | Wins in 48 attempts | Win rate | First move by which 80% had won |
| --- | ---: | ---: | --- |
| Highest immediate payoff | 41 | 85.4% | 13 |
| Random legal move | 11 | 22.9% | Target unreached at 13 moves |

## Run the analysis

From this directory, run `python3 move_budget.py`. To try a different threshold, run `python3 move_budget.py --target 50`. Both commands use the included results and Python’s standard library.

The C# simulator uses the same board, cascade, and move rules as the Unity game. It generated the results for this original example on a 9-by-8 board with six tile colors. Replaying seed 127 reproduced every recorded outcome. The example level and the finish counts are included here. `move_budget.py` analyzes those results independently of the game.

## Why the denominator matters

For 80% of 48 attempts to finish, the **39th** finish must occur within the budget. Sorting only the winning runs and taking 80% of those would make even the random bot appear to meet the goal. A losing run tells us only that the bot needed more than 13 moves. Its eventual finish time is unknown.

These rates describe the two strategies on this set of boards. For a design decision, replay a fresh set of seeds and compare the result with human playtests.

## Run the agentic coding demo

The worker gets a ticket to repair a rounding error in a temporary copy of the analyzer. The validator checks the proposed Python edit against independent threshold calculations and the saved simulator results. For 48 attempts at an 80% target, the correct answer is 39 wins.

Clone the repository and enter its directory:

```sh
git clone https://github.com/jeffscm/match3-move-budget.git
cd match3-move-budget
```

**Replay** requires Python 3.9 or newer and uses only the standard library. The first scripted candidate rounds the threshold down to 38. The validator rejects it, accepts the corrected second candidate and prints the diff.

```sh
python3 demo.py
```

**Live** also requires a signed-in [Codex CLI](https://developers.openai.com/codex/cli/) on your PATH and network access. Run `codex login` if needed, then start the worker:

```sh
python3 demo.py --live
```

The model proposes a single assignment. The demo checks its syntax and allowed operations before running it. A failed check feeds the candidate and the failure back to the model, with up to three attempts. A passing edit prints a patch and exits successfully. Live output varies by model. Both modes leave the checkout unchanged.
