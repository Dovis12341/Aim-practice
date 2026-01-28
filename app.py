import os
from flask import Flask, render_template, request, session, redirect, url_for
from blackjack.engine import Hand, Deck

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'blackjack-secret-key')

def init_game():
    if 'balance' not in session:
        session['balance'] = 1000
    if 'deck' not in session or not session['deck'].get('cards'):
        deck = Deck()
        session['deck'] = deck.to_dict()
    if 'player_hand' not in session:
        session['player_hand'] = []
    if 'dealer_hand' not in session:
        session['dealer_hand'] = []
    if 'game_over' not in session:
        session['game_over'] = True
    if 'waiting_for_action' not in session:
        session['waiting_for_action'] = False
    if 'message' not in session:
        session['message'] = "Welcome to Blackjack! Place a bet to start."

def get_deck():
    return Deck.from_dict(session['deck'])

def save_deck(deck):
    session['deck'] = deck.to_dict()

@app.route('/')
def index():
    init_game()
    player_total = Hand(session['player_hand']).calculate_total() if session['player_hand'] else 0

    # Hide dealer's second card if game is not over
    display_dealer_hand = session['dealer_hand']
    dealer_total = Hand(session['dealer_hand']).calculate_total() if session['dealer_hand'] else 0

    if not session['game_over'] and session['dealer_hand']:
        display_dealer_hand = [session['dealer_hand'][0], '?']
        dealer_total = Hand([session['dealer_hand'][0]]).calculate_total()

    return render_template('index.html',
                           balance=session['balance'],
                           player_hand=session['player_hand'],
                           player_total=player_total,
                           dealer_hand=display_dealer_hand,
                           dealer_total=dealer_total,
                           game_over=session['game_over'],
                           message=session['message'],
                           waiting_for_action=session['waiting_for_action'],
                           current_bet=session.get('current_bet', 0))

@app.route('/deal', methods=['POST'])
def deal():
    init_game()
    try:
        bet = int(request.form.get('bet', 10))
    except ValueError:
        session['message'] = "Invalid bet amount."
        return redirect(url_for('index'))

    if bet > session['balance']:
        session['message'] = "You don't have enough money!"
        return redirect(url_for('index'))
    if bet <= 0:
        session['message'] = "Bet must be positive."
        return redirect(url_for('index'))

    deck = get_deck()
    player_hand = [deck.draw(), deck.draw()]
    dealer_hand = [deck.draw(), deck.draw()]
    save_deck(deck)

    session['player_hand'] = player_hand
    session['dealer_hand'] = dealer_hand
    session['current_bet'] = bet
    session['game_over'] = False
    session['message'] = f"Hand dealt. Good luck!"
    session['waiting_for_action'] = True

    # Check for immediate blackjacks
    p_hand = Hand(player_hand)
    d_hand = Hand(dealer_hand)

    if p_hand.is_blackjack() or d_hand.is_blackjack():
        return finish_game()

    return redirect(url_for('index'))

@app.route('/hit', methods=['POST'])
def hit():
    if session.get('game_over') or not session.get('waiting_for_action'):
        return redirect(url_for('index'))

    deck = get_deck()
    session['player_hand'].append(deck.draw())
    save_deck(deck)
    session.modified = True

    if Hand(session['player_hand']).is_bust():
        return finish_game()

    return redirect(url_for('index'))

@app.route('/stand', methods=['POST'])
def stand():
    if session.get('game_over') or not session.get('waiting_for_action'):
        return redirect(url_for('index'))

    return finish_game()

@app.route('/double', methods=['POST'])
def double():
    if session.get('game_over') or not session.get('waiting_for_action'):
        return redirect(url_for('index'))

    if session['balance'] < session['current_bet'] * 2:
        session['message'] = "Not enough balance to double!"
        return redirect(url_for('index'))

    session['current_bet'] *= 2
    deck = get_deck()
    session['player_hand'].append(deck.draw())
    save_deck(deck)
    session.modified = True

    return finish_game()

def finish_game():
    session['waiting_for_action'] = False
    player_hand = Hand(session['player_hand'])
    dealer_cards = session['dealer_hand']
    deck = get_deck()

    # Dealer hits until 17 if player didn't bust
    if not player_hand.is_bust():
        d_hand = Hand(dealer_cards)
        while d_hand.calculate_total() < 17:
            dealer_cards.append(deck.draw())
            d_hand = Hand(dealer_cards)
        save_deck(deck)
        session['dealer_hand'] = dealer_cards
        session.modified = True

    p_total = player_hand.calculate_total()
    d_hand = Hand(session['dealer_hand'])
    d_total = d_hand.calculate_total()

    bet = session['current_bet']

    if player_hand.is_bust():
        session['balance'] -= bet
        session['message'] = f"Bust! You lost ${bet}."
    elif d_hand.is_bust():
        session['balance'] += bet
        session['message'] = f"Dealer busts! You won ${bet}."
    elif player_hand.is_blackjack() and not d_hand.is_blackjack():
        win_amt = int(bet * 1.5)
        session['balance'] += win_amt
        session['message'] = f"Blackjack! You won ${win_amt}."
    elif d_hand.is_blackjack() and not player_hand.is_blackjack():
        session['balance'] -= bet
        session['message'] = f"Dealer has Blackjack! You lost ${bet}."
    elif p_total > d_total:
        session['balance'] += bet
        session['message'] = f"You won ${bet}."
    elif p_total < d_total:
        session['balance'] -= bet
        session['message'] = f"You lost ${bet}."
    else:
        session['message'] = "Push!"

    session['game_over'] = True
    return redirect(url_for('index'))

@app.route('/reset')
def reset():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true',
            host='0.0.0.0',
            port=int(os.environ.get('PORT', 5000)))
