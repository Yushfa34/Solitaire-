import random
import copy
from game.card import Card
from game.stack import Stack
from game.queue import Queue
from game.move_validator import MoveValidator


class GameState:
    """Stores a snapshot of the game (for undo/redo)"""
    def __init__(self, tableau, foundation, stockpile, waste, score):
        self.tableau = tableau
        self.foundation = foundation
        self.stockpile = stockpile
        self.waste = waste
        self.score = score


class SolitaireGame:
    """The actual game logic"""

    def __init__(self):
        self.tableau = [Stack() for _ in range(7)]
        self.foundation = [Stack() for _ in range(4)]
        self.stockpile = Queue()
        self.waste = Stack()
        self.score = 0
        self.moves = 0
        self.undo_stack = Stack()
        self.redo_stack = Stack()
        self.initialize_game()

    def initialize_game(self):
        """Setup and shuffle deck"""
        deck = self.create_deck()
        random.shuffle(deck)

        deck_idx = 0
        for pile_idx in range(7):
            for card_idx in range(pile_idx + 1):
                card = deck[deck_idx]
                if card_idx == pile_idx:
                    card.face_up = True
                self.tableau[pile_idx].push(card)
                deck_idx += 1

        while deck_idx < len(deck):
            self.stockpile.enqueue(deck[deck_idx])
            deck_idx += 1

    def create_deck(self):
        """Create 52 cards"""
        deck = []
        for suit in Card.SUITS:
            for rank in Card.RANKS:
                deck.append(Card(suit, rank))
        return deck

    def _save_state(self):
        """Save game state for undo"""
        state = GameState(
            tableau=[Stack() for _ in range(7)],
            foundation=[Stack() for _ in range(4)],
            stockpile=Queue(),
            waste=Stack(),
            score=self.score
        )

        for i in range(7):
            for card in self.tableau[i].get_all():
                state.tableau[i].push(copy.copy(card))

        for i in range(4):
            for card in self.foundation[i].get_all():
                state.foundation[i].push(copy.copy(card))

        for card in list(self.stockpile.items):
            state.stockpile.enqueue(copy.copy(card))

        for card in self.waste.get_all():
            state.waste.push(copy.copy(card))

        self.undo_stack.push(state)
        self.redo_stack = Stack()

    def _restore_state(self, state):
        """Restore game from saved state"""
        self.tableau = state.tableau
        self.foundation = state.foundation
        self.stockpile = state.stockpile
        self.waste = state.waste
        self.score = state.score

    def draw_from_stockpile(self):
        """Draw 3 cards from stockpile to waste pile"""
        self._save_state()

        # Recycle waste to stockpile if stockpile empty
        if self.stockpile.is_empty():
            if self.waste.is_empty():
                return False
            
            while not self.waste.is_empty():
                card = self.waste.pop()
                card.face_up = False
                self.stockpile.enqueue(card)
            return True

        # Draw up to 3 cards
        cards_drawn = 0
        while cards_drawn < 3 and not self.stockpile.is_empty():
            card = self.stockpile.dequeue()
            card.face_up = True
            self.waste.push(card)
            cards_drawn += 1

        return True

    def get_waste_cards(self):
        """Get last 3 cards from waste pile for display"""
        all_cards = self.waste.get_all()
        # Return last 3 cards (or fewer if less than 3)
        return all_cards[-3:] if len(all_cards) > 0 else []

    def get_waste_top_card(self):
        """Get the top card of waste pile"""
        return self.waste.peek()

    def move_to_foundation(self, source_type, source_idx, foundation_idx):
        """Move card to foundation pile"""
        card = self._get_card(source_type, source_idx)

        if not card or not MoveValidator.can_move_to_foundation(card, self.foundation[foundation_idx]):
            return False

        self._save_state()

        self._remove_card(source_type, source_idx)
        self.foundation[foundation_idx].push(card)
        self.score += 15
        self.moves += 1
        return True

    def move_sequence_to_tableau(self, source_type, source_idx, target_idx):
        """Move card or entire face-up sequence to tableau"""
        
        if source_type == 'waste':
            # Waste pile: only move the top card
            source_pile = self.waste
            target_pile = self.tableau[target_idx]
            
            if source_pile.is_empty():
                return False
            
            card = source_pile.peek()
            
            # Validate move
            if target_pile.is_empty():
                if card.rank != 'K':
                    return False
            else:
                if not MoveValidator.can_move_to_tableau(card, target_pile):
                    return False
            
            # Save state and move
            self._save_state()
            source_pile.pop()
            target_pile.push(card)
            self.score += 10
            self.moves += 1
            return True
        
        elif source_type == 'tableau':
            # Tableau: can move sequences
            source_pile = self.tableau[source_idx]
            target_pile = self.tableau[target_idx]

            if source_pile.is_empty():
                return False

            # Get all cards in source pile
            source_cards = source_pile.get_all()
            
            # Find first face-up card
            first_face_up_idx = None
            for i, card in enumerate(source_cards):
                if card.face_up:
                    first_face_up_idx = i
                    break
            
            if first_face_up_idx is None:
                return False
            
            # Get the sequence starting from first face-up card
            sequence = source_cards[first_face_up_idx:]
            first_card = sequence[0]
            
            # Validate the move
            if target_pile.is_empty():
                if first_card.rank != 'K':
                    return False
            else:
                if not MoveValidator.can_move_to_tableau(first_card, target_pile):
                    return False
            
            # Save state before moving
            self._save_state()
            
            # Remove sequence from source using pop()
            for _ in range(len(sequence)):
                source_pile.pop()
            
            # Add sequence to target
            for card in sequence:
                target_pile.push(card)
            
            # Flip new top card in source if needed
            if not source_pile.is_empty():
                top = source_pile.peek()
                if not top.face_up:
                    top.face_up = True
            
            self.score += 10 * len(sequence)
            self.moves += 1
            return True
        
        return False

    def undo(self):
        """Undo last move"""
        if self.undo_stack.is_empty():
            return False

        # Save current state for redo
        current_state = GameState(
            tableau=[Stack() for _ in range(7)],
            foundation=[Stack() for _ in range(4)],
            stockpile=Queue(),
            waste=Stack(),
            score=self.score
        )

        for i in range(7):
            for card in self.tableau[i].get_all():
                current_state.tableau[i].push(copy.copy(card))

        for i in range(4):
            for card in self.foundation[i].get_all():
                current_state.foundation[i].push(copy.copy(card))

        for card in list(self.stockpile.items):
            current_state.stockpile.enqueue(copy.copy(card))

        for card in self.waste.get_all():
            current_state.waste.push(copy.copy(card))

        self.redo_stack.push(current_state)

        # Restore previous state
        previous_state = self.undo_stack.pop()
        self._restore_state(previous_state)
        self.moves = max(0, self.moves - 1)
        return True

    def redo(self):
        """Redo last undone move"""
        if self.redo_stack.is_empty():
            return False

        # Save current state for undo
        current_state = GameState(
            tableau=[Stack() for _ in range(7)],
            foundation=[Stack() for _ in range(4)],
            stockpile=Queue(),
            waste=Stack(),
            score=self.score
        )

        for i in range(7):
            for card in self.tableau[i].get_all():
                current_state.tableau[i].push(copy.copy(card))

        for i in range(4):
            for card in self.foundation[i].get_all():
                current_state.foundation[i].push(copy.copy(card))

        for card in list(self.stockpile.items):
            current_state.stockpile.enqueue(copy.copy(card))

        for card in self.waste.get_all():
            current_state.waste.push(copy.copy(card))

        self.undo_stack.push(current_state)

        # Restore next state
        next_state = self.redo_stack.pop()
        self._restore_state(next_state)
        self.moves += 1
        return True

    def _get_card(self, source_type, source_idx):
        """Get card without removing it"""
        if source_type == 'tableau':
            return self.tableau[source_idx].peek()
        elif source_type == 'waste':
            return self.waste.peek()
        return None

    def _remove_card(self, source_type, source_idx):
        """Remove card from source"""
        if source_type == 'tableau':
            self.tableau[source_idx].pop()
        elif source_type == 'waste':
            self.waste.pop()

    def is_won(self):
        """Check if won"""
        return all(f.size() == 13 for f in self.foundation)

    def get_game_state(self):
        """Get current state"""
        return {
            'score': self.score,
            'moves': self.moves,
            'tableau': [self.tableau[i].get_all() for i in range(7)],
            'foundation': [self.foundation[i].peek() for i in range(4)],
            'stockpile_size': self.stockpile.size(),
            'waste_card': self.waste.peek(),
            'won': self.is_won()
        }

    def reset_game(self):
        """Start new game"""
        self.__init__()

    def can_undo(self):
        """Check if undo is available"""
        return not self.undo_stack.is_empty()

    def can_redo(self):
        """Check if redo is available"""
        return not self.redo_stack.is_empty()
