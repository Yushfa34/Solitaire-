import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import time
from game.game_logic import SolitaireGame 
from game.card import Card

MAIN_BG = '#0f4c75'
HEADER_BG = "#153D51"
HIGHLIGHT_BG = '#1b7d8f'

class SolitaireGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Solitaire")
        self.root.geometry("1400x900")
        self.root.configure(bg=MAIN_BG)

        self.game = SolitaireGame()
        self.selected_card = None
        self.selected_source = None
        self.start_time = time.time()

        self.load_images()
        self.create_ui()
        self.update_timer()

    def load_images(self):
        self.card_images = {}
        try:
            sprite = Image.open("cards_sprite.png")
            card_width = sprite.width // 13
            card_height = sprite.height // 4

            for suit_idx, suit in enumerate(Card.SUITS):
                for rank_idx, rank in enumerate(Card.RANKS):
                    x = rank_idx * card_width
                    y = suit_idx * card_height
                    card_img = sprite.crop((x, y, x + card_width, y + card_height))
                    card_img = card_img.resize((90, 135), Image.Resampling.LANCZOS)
                    self.card_images[f"{rank}{suit}"] = ImageTk.PhotoImage(card_img)

            back_img = Image.open("card_back.png").resize((90, 135), Image.Resampling.LANCZOS)
            self.back_image = ImageTk.PhotoImage(back_img)

            empty_img = Image.open("empty.png").resize((90, 135), Image.Resampling.LANCZOS)
            self.empty_image = ImageTk.PhotoImage(empty_img)
        except Exception as e:
            messagebox.showerror("Error", f"Image loading failed: {e}")

    def create_ui(self):
        # Header
        header = tk.Frame(self.root, bg=HEADER_BG, height=50)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        tk.Button(header, text="☰ Menu", bg=HEADER_BG, fg='white', font=('Arial', 11, 'bold'),
                  relief=tk.FLAT, command=self.show_menu).pack(side=tk.LEFT, padx=15, pady=8)
        tk.Button(header, text="New Game", bg=HEADER_BG, fg='white', font=('Arial', 11, 'bold'),
                  relief=tk.FLAT, command=self.new_game).pack(side=tk.LEFT, padx=5, pady=8)

        tk.Label(header, text="Level : Easy", bg=HEADER_BG, fg='white',
                 font=('Arial', 11, 'bold')).pack(side=tk.LEFT, padx=20)

        self.score_label = tk.Label(header, text="Score 0", bg=HEADER_BG, fg='white', font=('Arial', 11, 'bold'))
        self.score_label.pack(side=tk.LEFT, padx=30)

        self.timer_label = tk.Label(header, text="Time 0:00", bg=HEADER_BG, fg='white', font=('Arial', 11, 'bold'))
        self.timer_label.pack(side=tk.RIGHT, padx=30)

        # Undo/Redo buttons
        self.undo_btn = tk.Button(header, text="↶ Undo", bg=HEADER_BG, fg='white', font=('Arial', 10, 'bold'),
                                  relief=tk.FLAT, command=self.undo_move)
        self.undo_btn.pack(side=tk.RIGHT, padx=5, pady=8)

        self.redo_btn = tk.Button(header, text="↷ Redo", bg=HEADER_BG, fg='white', font=('Arial', 10, 'bold'),
                                  relief=tk.FLAT, command=self.redo_move)
        self.redo_btn.pack(side=tk.RIGHT, padx=5, pady=8)

        # Main game area
        main_frame = tk.Frame(self.root, bg=MAIN_BG)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Top section
        top_section = tk.Frame(main_frame, bg=MAIN_BG)
        top_section.pack(fill=tk.X, pady=(0, 20))

        # Stockpile and Waste
        left_top = tk.Frame(top_section, bg=MAIN_BG)
        left_top.pack(side=tk.LEFT, padx=5)

        self.stockpile_btn = tk.Button(left_top, command=self.draw_card, relief=tk.FLAT,
                                       bg=MAIN_BG, activebackground=MAIN_BG)
        self.stockpile_btn.pack(side=tk.LEFT, padx=3)

        # Waste pile frame (for 3 cards)
        self.waste_frame = tk.Frame(left_top, bg=MAIN_BG, width=150, height=135)
        self.waste_frame.pack(side=tk.LEFT, padx=5)
        self.waste_frame.pack_propagate(False)

        # Foundation
        foundation_frame = tk.Frame(top_section, bg=MAIN_BG)
        foundation_frame.pack(side=tk.RIGHT, padx=2)

        self.foundation_labels = []
        for i in range(4):
            label = tk.Label(foundation_frame, relief=tk.GROOVE, bg=MAIN_BG, cursor="hand2")
            label.pack(side=tk.LEFT, padx=3)
            label.bind("<Button-1>", lambda e, idx=i: self.on_foundation_click(idx))
            self.foundation_labels.append(label)

        # Tableau
        tableau_frame = tk.Frame(main_frame, bg=MAIN_BG)
        tableau_frame.pack(fill=tk.BOTH, expand=True)

        self.tableau_frames = []
        for i in range(7):
            frame = tk.Frame(tableau_frame, bg=MAIN_BG, width=90, height=500)
            frame.pack(side=tk.LEFT, padx=8)
            frame.pack_propagate(False)
            self.tableau_frames.append(frame)

        self.refresh_display()

    def draw_card(self):
        if self.game.draw_from_stockpile():
            self.refresh_display()

    def on_waste_click(self, event):
        """Handle waste pile click - only top card is movable"""
        if not self.game.waste.is_empty():
            card = self.game.waste.peek()
            
            if self.selected_source is None:
                # Select the top waste card
                self.selected_card = card
                self.selected_source = ('waste', 0)
            else:
                # Deselect if already selected
                self.selected_card = None
                self.selected_source = None
            
            self.refresh_display()

    def on_tableau_click(self, idx):
        """Handle tableau pile click"""
        if not self.game.tableau[idx].is_empty():
            card = self.game.tableau[idx].peek()
            
            # Flip face-down card
            if not card.face_up:
                card.face_up = True
                self.refresh_display()
                return

            # Select card
            if self.selected_source is None:
                self.selected_card = card
                self.selected_source = ('tableau', idx)
                self.refresh_display()
            else:
                # Try to move from selected source to this tableau
                src_type, src_idx = self.selected_source
                if self.game.move_sequence_to_tableau(src_type, src_idx, idx):
                    self.selected_card = None
                    self.selected_source = None
                else:
                    # Invalid move - deselect
                    self.selected_card = None
                    self.selected_source = None
                self.refresh_display()
        else:
            # Empty tableau pile clicked
            if self.selected_source is not None:
                src_type, src_idx = self.selected_source
                if self.game.move_sequence_to_tableau(src_type, src_idx, idx):
                    pass  # Move succeeded
                
            self.selected_card = None
            self.selected_source = None
            self.refresh_display()

    def on_foundation_click(self, idx):
        if self.selected_source and self.selected_card:
            if self.selected_card.suit == Card.SUITS[idx]:
                if self.game.move_to_foundation(self.selected_source[0], self.selected_source[1], idx):
                    self.selected_card = None
                    self.selected_source = None
                    self.refresh_display()

                    if self.game.is_won():
                        messagebox.showinfo("Victory!", f"You won! Score: {self.game.score}")

    def undo_move(self):
        if self.game.undo():
            self.refresh_display()

    def redo_move(self):
        if self.game.redo():
            self.refresh_display()

    def refresh_display(self):
        img = self.back_image if not self.game.stockpile.is_empty() else self.empty_image
        self.stockpile_btn.config(image=img, width=90, height=135)

        # Display waste pile (up to 3 cards with offset)
        for widget in self.waste_frame.winfo_children():
            widget.destroy()
        
        waste_cards = self.game.get_waste_cards()
        x_offset = 30  # Overlap between cards
        
        if waste_cards:
            for j, card in enumerate(waste_cards):
                img = self.card_images.get(str(card))
                lbl = tk.Label(self.waste_frame, image=img, bg=MAIN_BG, cursor="hand2", relief=tk.RAISED)
                lbl.image = img
                lbl.place(x=j * x_offset, y=0, width=90, height=135)
                lbl.bind("<Button-1>", lambda e: self.on_waste_click(e))
                lbl.lift()
        else:
            lbl = tk.Label(self.waste_frame, image=self.empty_image, bg=MAIN_BG, relief=tk.GROOVE, bd=2)
            lbl.image = self.empty_image
            lbl.place(x=0, y=0, width=90, height=135)

        for i, f in enumerate(self.game.foundation):
            if not f.is_empty():
                img = self.card_images.get(str(f.peek()))
                self.foundation_labels[i].config(image=img, width=90, height=135, bg=MAIN_BG)
            else:
                self.foundation_labels[i].config(image=self.empty_image, width=90, height=135, bg=MAIN_BG)

        # Tableau with overlapping cards
        for i, t in enumerate(self.game.tableau):
            for widget in self.tableau_frames[i].winfo_children():
                widget.destroy()

            y_offset = 30  # Vertical spacing for card overlap
            cards = t.items

            if cards:
                for j, card in enumerate(cards):
                    img = self.card_images.get(str(card)) if card.face_up else self.back_image
                    lbl = tk.Label(self.tableau_frames[i], image=img, bg=MAIN_BG, bd=0, cursor="hand2", relief=tk.RAISED)
                    lbl.image = img
                    lbl.place(x=0, y=j * y_offset, width=90, height=135)
                    lbl.bind("<Button-1>", lambda e, idx=i: self.on_tableau_click(idx))
                    lbl.lift()  # Bring to front
            else:
                # Empty pile - still clickable
                lbl = tk.Label(self.tableau_frames[i], image=self.empty_image, bg=MAIN_BG, relief=tk.GROOVE, bd=2, cursor="hand2")
                lbl.image = self.empty_image
                lbl.place(x=0, y=0, width=90, height=135)
                lbl.bind("<Button-1>", lambda e, idx=i: self.on_tableau_click(idx))

        self.score_label.config(text=f"Score {self.game.score}")

        # Update undo/redo button states
        self.undo_btn.config(state=tk.NORMAL if self.game.can_undo() else tk.DISABLED)
        self.redo_btn.config(state=tk.NORMAL if self.game.can_redo() else tk.DISABLED)

    def update_timer(self):
        elapsed = int(time.time() - self.start_time)
        minutes = elapsed // 60
        seconds = elapsed % 60
        self.timer_label.config(text=f"Time {minutes}:{seconds:02d}")
        self.root.after(1000, self.update_timer)

    def new_game(self):
        self.game.reset_game()
        self.selected_card = None
        self.selected_source = None
        self.start_time = time.time()
        self.refresh_display()

    def show_menu(self):
        messagebox.showinfo("Menu", "Game Menu\n\n- New Game\n- Settings\n- Help\n- Exit")