import argparse
import sys
from blackjack.engine import Hand, Calculator, DealerProbs

def main():
    parser = argparse.ArgumentParser(description='Blackjack Win Probability Calculator')
    parser.add_argument('--dealer', type=str, required=True, help='Dealer upcard (2-10, J, Q, K, A)')
    parser.add_argument('--player', type=str, nargs='+', required=True, help='Player cards (2-10, J, Q, K, A)')
    parser.add_argument('--h17', action='store_true', help='Dealer hits on soft 17 (default: Stand on soft 17)')

    args = parser.parse_args()

    # Validate cards
    valid_cards = [str(i) for i in range(2, 11)] + ['J', 'Q', 'K', 'A', '10']
    if args.dealer.upper() not in valid_cards:
        print(f"Invalid dealer card: {args.dealer}")
        sys.exit(1)

    for card in args.player:
        if card.upper() not in valid_cards:
            print(f"Invalid player card: {card}")
            sys.exit(1)

    player_hand = Hand(args.player)
    dealer_upcard = args.dealer.upper()
    stand_on_soft_17 = not args.h17

    calc = Calculator(stand_on_soft_17=stand_on_soft_17)
    dealer_probs_gen = DealerProbs(stand_on_soft_17=stand_on_soft_17)

    print(f"--- Blackjack Calculator ---")
    print(f"Player Hand: {player_hand.cards} (Total: {player_hand.calculate_total()}{' Soft' if player_hand.is_soft() else ''})")
    print(f"Dealer Upcard: {dealer_upcard}")
    print(f"Rules: {'Stand' if stand_on_soft_17 else 'Hit'} on Soft 17")
    print(f"----------------------------")

    if player_hand.is_bust():
        print("Player is BUST.")
        return

    # 1. Player Bust Probability (if hitting)
    player_bust_prob = calc.get_bust_prob(player_hand)
    print(f"Player Bust % (if hitting): {player_bust_prob*100:.2f}%")

    # 2. Dealer Bust Probability
    dealer_outcomes = dealer_probs_gen.get_probabilities(dealer_upcard)
    dealer_bust_prob = dealer_outcomes['Bust']
    print(f"Dealer Bust %: {dealer_bust_prob*100:.2f}%")

    # 3. Win Probabilities and Recommendations
    results = calc.calculate_win_probs(player_hand, dealer_upcard)

    print(f"\nMove Probabilities:")
    best_move = None
    max_ev = -float('inf')

    for move, data in results.items():
        ev = data['ev']
        probs = data['probs']
        print(f"  {move:6}: Win: {probs['win']*100:5.2f}% | Loss: {probs['loss']*100:5.2f}% | Push: {probs['push']*100:5.2f}% | EV: {ev:6.3f}")

        if ev > max_ev:
            max_ev = ev
            best_move = move

    print(f"\nRecommended Move: {best_move}")

    # User requested "win probability based on my cards"
    # I'll show the win probability of the recommended move.
    win_prob = results[best_move]['probs']['win']
    print(f"Overall Win Probability: {win_prob*100:.2f}%")

if __name__ == "__main__":
    main()
