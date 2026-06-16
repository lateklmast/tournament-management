import math
import random


def split_into_groups(participants, num_groups):
    """Randomly split participants into N balanced groups."""
    players = list(participants)
    random.shuffle(players)
    groups = [[] for _ in range(num_groups)]
    for i, p in enumerate(players):
        groups[i % num_groups].append(p)
    return groups


def round_robin_rounds(participants):
    """
    Generate round-robin schedule using the circle method.
    Returns list of rounds; each round is a list of (home, away) tuples.
    Handles odd counts with automatic byes (None is never returned in tuples).
    """
    players = list(participants)
    n = len(players)
    if n < 2:
        return []

    if n % 2 == 1:
        players.append(None)  # bye sentinel
        n += 1

    rounds = []
    for _ in range(n - 1):
        round_matches = []
        for i in range(n // 2):
            home = players[i]
            away = players[n - 1 - i]
            if home is not None and away is not None:
                round_matches.append((home, away))
        rounds.append(round_matches)
        # Rotate: keep index 0 fixed, rotate the rest clockwise
        players = [players[0]] + [players[-1]] + players[1:-1]

    return rounds


def bracket_size(n):
    """Smallest power of 2 that accommodates n participants."""
    return 2 ** math.ceil(math.log2(max(n, 2)))


def first_round_pairings(participants):
    """
    Seed-aware pairings for round 1 of single-elimination bracket.
    Seed 1 vs last, seed 2 vs second-to-last, etc.
    None means bye.
    """
    players = list(participants)
    size = bracket_size(len(players))
    seeded = players + [None] * (size - len(players))
    return [(seeded[i], seeded[size - 1 - i]) for i in range(size // 2)]
