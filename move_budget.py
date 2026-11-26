"""Estimate a match-3 move budget from a headless simulator's results."""

import argparse
import json
from pathlib import Path


def completion_budget(attempts, winning_moves, move_limit, target_percent):
    """Return the first move at which the requested share of all runs has won."""
    if type(attempts) is not int or attempts < 1:
        raise ValueError('attempts must be a positive integer')
    if type(move_limit) is not int or move_limit < 1:
        raise ValueError('moves must be a positive integer')
    if type(target_percent) is not int or not 1 <= target_percent <= 100:
        raise ValueError('target must be a whole percentage from 1 to 100')
    if not isinstance(winning_moves, list) or len(winning_moves) > attempts:
        raise ValueError('winningMoves must contain at most one finish per attempt')
    if any(type(move) is not int or not 1 <= move <= move_limit for move in winning_moves):
        raise ValueError('each finish must fall within the tested move budget')

    required_wins = (attempts * target_percent + 99) // 100
    if required_wins > len(winning_moves):
        return None
    return sorted(winning_moves)[required_wins - 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    example = Path(__file__).with_name('demo-results.json')
    parser.add_argument('report', nargs='?', default=example, type=Path)
    parser.add_argument('--target', type=int, default=80, metavar='PERCENT')
    args = parser.parse_args()
    try:
        results = json.loads(args.report.read_text(encoding='utf-8'))['results']
        if not isinstance(results, list) or not results:
            raise ValueError('results must be a nonempty list')
        lines = []
        for row in results:
            observed = row['winningMoves']
            budget = completion_budget(row['attempts'], observed, row['moves'], args.target)
            if 'wins' in row and row['wins'] != len(observed):
                raise ValueError('wins must match the number of recorded finishes')
            outcome = (f'{args.target}% reached at move {budget}' if budget is not None
                       else f'{args.target}% not reached by move {row["moves"]}')
            lines.append(f'Level {row["level"]} | {row["policy"]} | '
                         f'{len(observed)}/{row["attempts"]} wins | {outcome}')
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f'Invalid simulator report or target. {error}\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
