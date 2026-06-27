class Card:
    SUITS = ['D', 'C', 'H', 'S']
    RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']

    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank
        self.face_up = False

    def __str__(self):
        return f"{self.rank}{self.suit}"

    def get_rank_value(self):
        return self.RANKS.index(self.rank)

    def get_suit_index(self):
        return self.SUITS.index(self.suit)

    def is_red(self):
        return self.suit in ['H', 'D']

    def is_black(self):
        return self.suit in ['C', 'S']

    # ✅ Add these:
    @property
    def color(self):
        return 'red' if self.is_red() else 'black'

    @property
    def value(self):
        # King = 13, Queen = 12, ... Ace = 1
        return self.RANKS.index(self.rank) + 1
