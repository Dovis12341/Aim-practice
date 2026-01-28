from typing import List, Union
import random

class Hand:
    def __init__(self, cards: List[Union[int, str]]):
        """
        cards: List of card values. 2-10, 'J', 'Q', 'K', 'A'.
        """
        self.cards = [self._normalize_card(c) for c in cards]

    def _normalize_card(self, card: Union[int, str]) -> str:
        if isinstance(card, int):
            return str(card)
        return str(card).upper()

    @staticmethod
    def get_value(card: str) -> int:
        if card in ['J', 'Q', 'K']:
            return 10
        if card == 'A':
            return 11
        return int(card)

    def calculate_total(self) -> int:
        total = 0
        aces = 0
        for card in self.cards:
            val = self.get_value(card)
            total += val
            if card == 'A':
                aces += 1

        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total

    def is_bust(self) -> bool:
        return self.calculate_total() > 21

    def is_blackjack(self) -> bool:
        return len(self.cards) == 2 and self.calculate_total() == 21

    def is_soft(self) -> bool:
        total = 0
        aces = 0
        for card in self.cards:
            if card == 'A':
                aces += 1
                total += 11
            else:
                total += self.get_value(card)

        while total > 21 and aces > 0:
            total -= 10
            aces -= 1

        return aces > 0 and total <= 21

    def __repr__(self):
        return f"Hand({self.cards}, total={self.calculate_total()})"

class DealerProbs:
    def __init__(self, stand_on_soft_17: bool = True):
        self.stand_on_soft_17 = stand_on_soft_17
        self.memo = {}

    def get_probabilities(self, upcard: str) -> dict:
        """
        Returns probabilities of dealer outcomes: {17: p, 18: p, 19: p, 20: p, 21: p, 'Bust': p}
        """
        initial_hand_total = Hand.get_value(upcard)
        is_soft = (upcard == 'A')

        return self._calculate(initial_hand_total, is_soft)

    def _calculate(self, total: int, is_soft: bool) -> dict:
        state = (total, is_soft)
        if state in self.memo:
            return self.memo[state]

        if total > 21:
            return {v: 0.0 for v in [17, 18, 19, 20, 21]} | {'Bust': 1.0}

        if total >= 17:
            if total == 17 and is_soft and not self.stand_on_soft_17:
                # Hit on soft 17
                pass
            else:
                # Stand
                res = {v: 0.0 for v in [17, 18, 19, 20, 21]} | {'Bust': 0.0}
                res[total] = 1.0
                return res

        # Draw another card
        outcomes = {v: 0.0 for v in [17, 18, 19, 20, 21]} | {'Bust': 0.0}

        card_probs = {
            '2': 1/13, '3': 1/13, '4': 1/13, '5': 1/13, '6': 1/13,
            '7': 1/13, '8': 1/13, '9': 1/13, '10': 4/13, 'A': 1/13
        }

        for card, prob in card_probs.items():
            v = Hand.get_value(card)
            if card == 'A':
                if total + 11 <= 21:
                    nt, ns = total + 11, True
                else:
                    nt, ns = total + 1, is_soft
            else:
                if total + v <= 21:
                    nt, ns = total + v, is_soft
                elif is_soft:
                    nt, ns = total + v - 10, False
                else:
                    nt, ns = total + v, False

            card_outcomes = self._calculate(nt, ns)
            for v_out, p_out in card_outcomes.items():
                outcomes[v_out] += prob * p_out

        self.memo[state] = outcomes
        return outcomes

class Calculator:
    def __init__(self, stand_on_soft_17: bool = True):
        self.dealer_probs_gen = DealerProbs(stand_on_soft_17)
        self.hit_memo = {}

    def get_bust_prob(self, hand: Hand) -> float:
        if hand.calculate_total() > 21:
            return 1.0

        prob_bust = 0.0
        card_probs = {
            '2': 1/13, '3': 1/13, '4': 1/13, '5': 1/13, '6': 1/13,
            '7': 1/13, '8': 1/13, '9': 1/13, '10': 4/13, 'A': 1/13
        }

        for card, prob in card_probs.items():
            new_cards = hand.cards + [card]
            if Hand(new_cards).is_bust():
                prob_bust += prob
        return prob_bust

    def calculate_win_probs(self, player_hand: Hand, dealer_upcard: str) -> dict:
        dealer_outcomes = self.dealer_probs_gen.get_probabilities(dealer_upcard)
        self.hit_memo = {}

        stand_ev, stand_probs = self._stand_results(player_hand.calculate_total(), dealer_outcomes)
        hit_ev, hit_probs = self._hit_results(player_hand.calculate_total(), player_hand.is_soft(), dealer_outcomes)

        double_ev, double_probs = self._double_results(player_hand.calculate_total(), player_hand.is_soft(), dealer_outcomes)

        results = {
            'Stand': {'ev': stand_ev, 'probs': stand_probs},
            'Hit': {'ev': hit_ev, 'probs': hit_probs},
            'Double': {'ev': double_ev, 'probs': double_probs}
        }

        if len(player_hand.cards) == 2 and player_hand.cards[0] == player_hand.cards[1]:
            split_ev, split_probs = self._split_results(player_hand.cards[0], dealer_upcard, dealer_outcomes)
            results['Split'] = {'ev': split_ev, 'probs': split_probs}

        return results

    def _stand_results(self, total: int, dealer_outcomes: dict) -> (float, dict):
        if total > 21:
            return -1.0, {'win': 0.0, 'loss': 1.0, 'push': 0.0}

        win_p = dealer_outcomes['Bust']
        loss_p = 0.0
        push_p = 0.0

        for d_total, d_p in dealer_outcomes.items():
            if d_total == 'Bust': continue
            if total > d_total:
                win_p += d_p
            elif total < d_total:
                loss_p += d_p
            else:
                push_p += d_p

        ev = win_p - loss_p
        return ev, {'win': win_p, 'loss': loss_p, 'push': push_p}

    def _hit_results(self, total: int, is_soft: bool, dealer_outcomes: dict) -> (float, dict):
        state = (total, is_soft)
        if state in self.hit_memo:
            return self.hit_memo[state]

        if total > 21:
            return -1.0, {'win': 0.0, 'loss': 1.0, 'push': 0.0}

        card_probs = {
            '2': 1/13, '3': 1/13, '4': 1/13, '5': 1/13, '6': 1/13,
            '7': 1/13, '8': 1/13, '9': 1/13, '10': 4/13, 'A': 1/13
        }

        total_ev = 0.0
        total_probs = {'win': 0.0, 'loss': 0.0, 'push': 0.0}

        for card, prob in card_probs.items():
            v = Hand.get_value(card)
            if card == 'A':
                if total + 11 <= 21:
                    nt, ns = total + 11, True
                else:
                    nt, ns = total + 1, is_soft
            else:
                if total + v <= 21:
                    nt, ns = total + v, is_soft
                elif is_soft:
                    nt, ns = total + v - 10, False
                else:
                    nt, ns = total + v, False

            if nt > 21:
                total_ev -= prob
                total_probs['loss'] += prob
            else:
                s_ev, s_p = self._stand_results(nt, dealer_outcomes)
                h_ev, h_p = self._hit_results(nt, ns, dealer_outcomes)

                if s_ev >= h_ev:
                    total_ev += prob * s_ev
                    for k in total_probs: total_probs[k] += prob * s_p[k]
                else:
                    total_ev += prob * h_ev
                    for k in total_probs: total_probs[k] += prob * h_p[k]

        self.hit_memo[state] = (total_ev, total_probs)
        return total_ev, total_probs

    def _double_results(self, total: int, is_soft: bool, dealer_outcomes: dict) -> (float, dict):
        card_probs = {
            '2': 1/13, '3': 1/13, '4': 1/13, '5': 1/13, '6': 1/13,
            '7': 1/13, '8': 1/13, '9': 1/13, '10': 4/13, 'A': 1/13
        }

        total_ev = 0.0
        total_probs = {'win': 0.0, 'loss': 0.0, 'push': 0.0}

        for card, prob in card_probs.items():
            v = Hand.get_value(card)
            if card == 'A':
                if total + 11 <= 21:
                    nt, ns = total + 11, True
                else:
                    nt, ns = total + 1, is_soft
            else:
                if total + v <= 21:
                    nt, ns = total + v, is_soft
                elif is_soft:
                    nt, ns = total + v - 10, False
                else:
                    nt, ns = total + v, False

            s_ev, s_p = self._stand_results(nt, dealer_outcomes)
            total_ev += prob * 2 * s_ev
            for k in total_probs: total_probs[k] += prob * s_p[k]

        return total_ev, total_probs

    def _split_results(self, card: str, dealer_upcard: str, dealer_outcomes: dict) -> (float, dict):
        card_probs = {
            '2': 1/13, '3': 1/13, '4': 1/13, '5': 1/13, '6': 1/13,
            '7': 1/13, '8': 1/13, '9': 1/13, '10': 4/13, 'A': 1/13
        }

        single_hand_ev = 0.0
        single_hand_probs = {'win': 0.0, 'loss': 0.0, 'push': 0.0}

        is_split_aces = (card == 'A')

        for second_card, prob in card_probs.items():
            h = Hand([card, second_card])
            if is_split_aces:
                ev, p = self._stand_results(h.calculate_total(), dealer_outcomes)
            else:
                s_ev, s_p = self._stand_results(h.calculate_total(), dealer_outcomes)
                h_ev, h_p = self._hit_results(h.calculate_total(), h.is_soft(), dealer_outcomes)
                d_ev, d_p = self._double_results(h.calculate_total(), h.is_soft(), dealer_outcomes)

                best_ev = max(s_ev, h_ev, d_ev)
                if best_ev == s_ev:
                    ev, p = s_ev, s_p
                elif best_ev == h_ev:
                    ev, p = h_ev, h_p
                else:
                    ev, p = d_ev, d_p

            single_hand_ev += prob * ev
            for k in single_hand_probs: single_hand_probs[k] += prob * p[k]

        return 2 * single_hand_ev, single_hand_probs

class Deck:
    def __init__(self, num_decks: int = 6):
        self.num_decks = num_decks
        self.reset()

    def reset(self):
        values = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
        self.cards = values * 4 * self.num_decks
        random.shuffle(self.cards)

    def draw(self) -> str:
        if not self.cards:
            self.reset()
        return self.cards.pop()

    def to_dict(self):
        return {"cards": self.cards, "num_decks": self.num_decks}

    @classmethod
    def from_dict(cls, data):
        deck = cls(data["num_decks"])
        deck.cards = data["cards"]
        return deck
