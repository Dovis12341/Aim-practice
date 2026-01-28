import pytest
from blackjack.engine import Hand, DealerProbs, Calculator

def test_hand_totals():
    assert Hand(['2', '3']).calculate_total() == 5
    assert Hand(['10', 'J']).calculate_total() == 20
    assert Hand(['A', '9']).calculate_total() == 20
    assert Hand(['A', 'A']).calculate_total() == 12
    assert Hand(['A', 'A', 'A']).calculate_total() == 13
    assert Hand(['A', '10']).calculate_total() == 21
    assert Hand(['A', '5', '10']).calculate_total() == 16
    assert Hand(['K', 'Q', 'A']).calculate_total() == 21

def test_hand_is_soft():
    assert Hand(['A', '5']).is_soft() == True
    assert Hand(['A', 'A']).is_soft() == True
    assert Hand(['A', '10']).is_soft() == True
    assert Hand(['A', '5', '10']).is_soft() == False
    assert Hand(['10', '6']).is_soft() == False
    assert Hand(['A', 'A', '9']).is_soft() == True # 1+11+9 = 21

def test_dealer_probs():
    dp = DealerProbs(stand_on_soft_17=True)
    # Dealer showing 6. Known bust prob ~42%
    probs6 = dp.get_probabilities('6')
    assert 0.42 < probs6['Bust'] < 0.43

    # Dealer showing Ace. Known bust prob ~11.6%
    probsA = dp.get_probabilities('A')
    assert 0.11 < probsA['Bust'] < 0.12

def test_calculator_bust_prob():
    calc = Calculator()
    # Cards that bust 20: 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K (all except Ace)
    # Prob = 12/13
    assert abs(calc.get_bust_prob(Hand(['10', '10'])) - 12/13) < 0.001

    # Total 11: should be 0 bust prob
    assert calc.get_bust_prob(Hand(['5', '6'])) == 0.0

    # Soft 21: should be 0 bust prob
    assert calc.get_bust_prob(Hand(['A', '10'])) == 0.0

def test_calculator_recommendation():
    calc = Calculator()
    # 11 vs 6 -> Double
    res = calc.calculate_win_probs(Hand(['5', '6']), '6')
    assert max(res, key=lambda k: res[k]['ev']) == 'Double'

    # 17 vs 6 -> Stand
    res = calc.calculate_win_probs(Hand(['10', '7']), '6')
    assert max(res, key=lambda k: res[k]['ev']) == 'Stand'

    # 12 vs 2 -> Hit
    res = calc.calculate_win_probs(Hand(['10', '2']), '2')
    assert max(res, key=lambda k: res[k]['ev']) == 'Hit'

    # A,A vs 10 -> Split
    res = calc.calculate_win_probs(Hand(['A', 'A']), '10')
    assert max(res, key=lambda k: res[k]['ev']) == 'Split'

    # 8,8 vs 9 -> Split
    res = calc.calculate_win_probs(Hand(['8', '8']), '9')
    assert max(res, key=lambda k: res[k]['ev']) == 'Split'
