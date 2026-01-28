from flask import Flask, render_template, session, jsonify, request
from blackjack.engine import Hand, Deck
import os

app = Flask(__name__)
app.secret_key = 'blackjack-secret-key' # Use a stable key for session persistence

def get_game_state():
    player_cards = session.get('player_cards', [])
    dealer_cards = session.get('dealer_cards', [])
    game_over = session.get('game_over', False)

    player_hand = Hand(player_cards)
    dealer_hand = Hand(dealer_cards)

    state = {
        'player_cards': player_cards,
        'dealer_cards': dealer_cards if game_over else [dealer_cards[0], '?'],
        'game_over': game_over,
        'message': session.get('message', ''),
        'player_total': player_hand.calculate_total(),
        'dealer_total': dealer_hand.calculate_total() if game_over else Hand([dealer_cards[0]]).calculate_total(),
        'balance': session.get('balance', 1000),
        'current_bet': session.get('current_bet', 0)
    }
    return state

@app.route('/')
def index():
    if 'balance' not in session:
        session['balance'] = 1000
    return render_template('index.html')

@app.route('/api/add_balance', methods=['POST'])
def add_balance():
    amount = request.json.get('amount', 100)
    session['balance'] = session.get('balance', 1000) + amount
    return jsonify(get_game_state())

@app.route('/api/new_game', methods=['POST'])
def new_game():
    bet = int(request.json.get('bet', 10))
    balance = session.get('balance', 1000)

    if bet > balance:
        return jsonify({'error': 'Insufficient balance'}), 400

    session['balance'] = balance - bet
    session['current_bet'] = bet

    deck = Deck()
    player_cards = [deck.deal(), deck.deal()]
    dealer_cards = [deck.deal(), deck.deal()]

    session['deck_cards'] = deck.cards
    session['player_cards'] = player_cards
    session['dealer_cards'] = dealer_cards
    session['game_over'] = False
    session['message'] = ''

    # Check for immediate blackjacks
    player_hand = Hand(player_cards)
    dealer_hand = Hand(dealer_cards)

    if player_hand.is_blackjack() and dealer_hand.is_blackjack():
        session['game_over'] = True
        session['message'] = 'Both have Blackjack! Push.'
        session['balance'] += bet # Return bet
    elif player_hand.is_blackjack():
        session['game_over'] = True
        session['message'] = 'Blackjack! You win!'
        session['balance'] += int(bet * 2.5) # 3:2 payout + original bet
    elif dealer_hand.is_blackjack():
        session['game_over'] = True
        session['message'] = 'Dealer has Blackjack! You lose.'

    return jsonify(get_game_state())

@app.route('/api/hit', methods=['POST'])
def hit():
    if session.get('game_over'):
        return jsonify(get_game_state())

    deck_cards = session.get('deck_cards', [])
    if not deck_cards:
        deck = Deck()
        deck_cards = deck.cards

    player_cards = session.get('player_cards', [])
    player_cards.append(deck_cards.pop())

    session['player_cards'] = player_cards
    session['deck_cards'] = deck_cards

    player_hand = Hand(player_cards)
    if player_hand.is_bust():
        session['game_over'] = True
        session['message'] = 'Bust! You lose.'

    return jsonify(get_game_state())

@app.route('/api/stand', methods=['POST'])
def stand():
    if session.get('game_over'):
        return jsonify(get_game_state())

    deck_cards = session.get('deck_cards', [])
    dealer_cards = session.get('dealer_cards', [])

    while Hand(dealer_cards).calculate_total() < 17:
        if not deck_cards:
            deck = Deck()
            deck_cards = deck.cards
        dealer_cards.append(deck_cards.pop())

    session['dealer_cards'] = dealer_cards
    session['deck_cards'] = deck_cards
    session['game_over'] = True

    player_total = Hand(session['player_cards']).calculate_total()
    dealer_total = Hand(dealer_cards).calculate_total()
    bet = session.get('current_bet', 0)

    if dealer_total > 21:
        session['message'] = 'Dealer busts! You win!'
        session['balance'] += bet * 2
    elif player_total > dealer_total:
        session['message'] = 'You win!'
        session['balance'] += bet * 2
    elif player_total < dealer_total:
        session['message'] = 'Dealer wins.'
    else:
        session['message'] = 'Push.'
        session['balance'] += bet # Return bet

    return jsonify(get_game_state())

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
