# Your code here
from phevaluator.evaluator import evaluate_cards
from logic import Move, Game, Player, HandRank, RockyPlayer, RandomPlayer
from collections import Counter
from multiprocessing import Pool, cpu_count
import random

# Feel free to set a seed for testing, otherwise leave commmented out to test your bot in a variety of random spots
# Note that you cannot set a seed and run the simulation in parallel
# random.seed(6767)

# How many heads up matches you want to simulate
MATCHES = 1000
# For development I recommend not processing in parallel as it can make it much harder to find errors
PARALLEL = False
# 运行第一次胜率75

class MyPlayer(Player):
    name = "UltimatePokerBot"

    ranks = "23456789TJQKA"
    suits = "dhsc"

    def card_value(self, card):
        return self.ranks.index(card[0])

    # --------------------------
    # Preflop strength
    # --------------------------

    def preflop_strength(self):

        r1 = self.card_value(self.cards[0])
        r2 = self.card_value(self.cards[1])

        suited = self.cards[0][1] == self.cards[1][1]

        pair = r1 == r2

        high = max(r1, r2)

        if pair and r1 >= 9:      # TT+
            return 0.9

        if pair and r1 >= 6:      # 77+
            return 0.75

        if high >= 10 and abs(r1-r2) <= 3:
            return 0.65

        if suited and abs(r1-r2) <= 2:
            return 0.60

        if high >= 9:
            return 0.55

        return 0.35

    # --------------------------
    # Monte Carlo equity
    # --------------------------

    def get_equity(self, community_cards, samples=200):

        deck = [r+s for r in self.ranks for s in self.suits]

        used = set(self.cards + community_cards)

        deck = [c for c in deck if c not in used]

        wins = 0
        ties = 0

        for _ in range(samples):

            random.shuffle(deck)

            opp = deck[:2]

            remaining = deck[2:]

            needed = 5 - len(community_cards)

            board = community_cards + remaining[:needed]

            my_rank = evaluate_cards(*board, *self.cards)
            opp_rank = evaluate_cards(*board, *opp)

            if my_rank < opp_rank:
                wins += 1
            elif my_rank == opp_rank:
                ties += 1

        return (wins + ties*0.5) / samples

    # --------------------------
    # Decision logic
    # --------------------------

    def move(self, community_cards, valid_moves, round_history, min_bet, max_bet):

        # -------- PREFLOP --------
        if not community_cards:

            strength = self.preflop_strength()

            if strength > 0.85:

                if Move.RAISE in valid_moves:
                    return (Move.RAISE, min(max_bet, min_bet*3))

                if Move.ALL_IN in valid_moves:
                    return Move.ALL_IN

            if strength > 0.65:

                if Move.RAISE in valid_moves:
                    return (Move.RAISE, min(max_bet, min_bet*2))

                if Move.CALL in valid_moves:
                    return Move.CALL

            if strength > 0.50:

                if Move.CALL in valid_moves:
                    return Move.CALL

                if Move.CHECK in valid_moves:
                    return Move.CHECK

            if Move.CHECK in valid_moves:
                return Move.CHECK

            return Move.FOLD

        # -------- POSTFLOP --------

        equity = self.get_equity(community_cards)

        pot = sum(x[1] for x in round_history)

        call_cost = round_history[-1][1] if round_history else 0

        pot_odds = call_cost / (pot + call_cost + 1)

        # Strong hand
        if equity > 0.75:

            if Move.RAISE in valid_moves:
                return (Move.RAISE, min(max_bet, min_bet*3))

            if Move.ALL_IN in valid_moves:
                return Move.ALL_IN

        # Good hand
        if equity > 0.60:

            if Move.RAISE in valid_moves:
                return (Move.RAISE, min(max_bet, min_bet*2))

            if Move.CALL in valid_moves:
                return Move.CALL

        # Marginal hand
        if equity > pot_odds:

            if Move.CALL in valid_moves:
                return Move.CALL

            if Move.CHECK in valid_moves:
                return Move.CHECK

        # Bluff chance
        if random.random() < 0.08:

            if Move.BET in valid_moves:
                return (Move.BET, min(max_bet, min_bet))

        if Move.CHECK in valid_moves:
            return Move.CHECK

        if Move.FOLD in valid_moves:
            return Move.FOLD

        return Move.CALL

def run_match(_: int) -> str:
    """Run a single match and return the winner's name."""
    p1, p2 = MyPlayer(), RandomPlayer()
    game = Game(p1, p2, debug=False)
    return game.simulate_hands().name

if __name__ == '__main__':
    win_counts = Counter()
    # This runs the large number of matches in parallel, which drastically speeds up computation time
    if (PARALLEL):
        with Pool(cpu_count()) as pool:
            results = pool.map(run_match, range(MATCHES))
            win_counts.update(results)
    else:
        for i in range(MATCHES):
            win_counts.update((run_match(i),)) 

    player_name, wins = win_counts.most_common(1)[0]
    print(f'{player_name} won the most with {wins}/{MATCHES} ({(wins / MATCHES) * 100:.2f}%)')
