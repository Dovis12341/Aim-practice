from flask import Flask, render_template, session, jsonify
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
        'dealer_total': dealer_hand.calculate_total() if game_over else Hand([dealer_cards[0]]).calculate_total()
    }
    return state

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/new_game', methods=['POST'])
def new_game():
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
    elif player_hand.is_blackjack():
        session['game_over'] = True
        session['message'] = 'Blackjack! You win!'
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

    if dealer_total > 21:
        session['message'] = 'Dealer busts! You win!'
    elif player_total > dealer_total:
        session['message'] = 'You win!'
    elif player_total < dealer_total:
        session['message'] = 'Dealer wins.'
    else:
        session['message'] = 'Push.'

    return jsonify(get_game_state())

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
