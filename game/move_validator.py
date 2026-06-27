class MoveValidator:
    @staticmethod
    def can_move_to_foundation(card, foundation_stack):
        """Check if card can move to foundation"""
        if foundation_stack.is_empty():
            return card.rank == 'A'
        top = foundation_stack.peek()
        return card.get_rank_value() == top.get_rank_value() + 1 and card.suit == top.suit

    @staticmethod
    def can_move_to_tableau(card, tableau_stack):
        """Check if card can move to tableau"""
        if tableau_stack.is_empty():
            return card.rank == 'K'
        top = tableau_stack.peek()
        # Check alternating colors
        if card.is_red() == top.is_red():
            return False
        # Check sequential rank
        return card.get_rank_value() == top.get_rank_value() - 1