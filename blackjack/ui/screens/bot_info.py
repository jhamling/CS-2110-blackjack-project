import pygame

from blackjack.players.roster import BOTS
from blackjack.ui.bot_pages import draw_bot_page
from blackjack.ui.draw import draw_paragraph, draw_text, rect as draw_rect, text_size
from blackjack.ui.panel import draw_keycap
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import (BODY_SIZE, CAPTION_SIZE, CARD_HOVER, FELT_DARK, FELT_GREEN, GOLD, GRAY,
                                   PANEL_RADIUS, RED, TEXT_SIZE, WHITE, WINDOW_WIDTH)
from blackjack.ui.states import SETUP
from blackjack.ui.widgets import Button

# What each bot does, one entry per roster key: the overview card's words (tagline and three one-liners) and
# the edge from simulate.py (README, "The bots"): 1,000,000 rounds per bot, 6 decks, seed 1, with double down
# and Hi-Lo deviations. The "More info" pages draw the rest from the bots' own tables (ui/bot_pages.py).
BOT_PAGES = {
    "mimic": {
        "tagline": "Plays like the dealer",
        "plays": "Hits below 17, stands on 17+. Never doubles or splits.",
        "bets": "Always the minimum ($10).",
        "counting": "None.",
        "edge": -5.67, "edge_range": 0.19, "per_100": -56.73,
    },
    "basic": {
        "tagline": "Plays the perfect chart",
        "plays": "Looks up its hand vs the dealer's card in the basic strategy chart.",
        "bets": "Always the minimum ($10).",
        "counting": "None.",
        "edge": -0.11, "edge_range": 0.20, "per_100": -1.18,
    },
    "hilo": {
        "tagline": "Counts cards, bets the count",
        "plays": "The chart, plus 17 plays it changes at high or low counts.",
        "bets": "$10 to $50: two units per point of true count over +1.",
        "counting": "Hi-Lo: 2-6 are +1, 10s and Aces -1, ÷ decks left.",
        "edge": 0.50, "edge_range": 0.25, "per_100": 7.78,
    },
    "ko": {
        "tagline": "The easy count",
        "plays": "The chart, exactly like Basic.",
        "bets": "$10, or $50 once the count reaches its key.",
        "counting": "Knock-Out: like Hi-Lo with 7s +1, and no dividing.",
        "edge": 0.48, "edge_range": 0.26, "per_100": 10.14,
    },
}
KEYS = tuple(BOT_PAGES)                 # page order: the roster's seating order

# Overview: one card per bot
CARD_TOP, CARD_HEIGHT = 112, 500
CARD_MARGIN, CARD_GAP = 24, 16
CARD_WIDTH = (WINDOW_WIDTH - 2 * CARD_MARGIN - (len(KEYS) - 1) * CARD_GAP) // len(KEYS)
CARD_PADDING = 18
MORE_HEIGHT = 46
EDGE_FROM_BOTTOM = 120          # the edge line, up from the card's bottom
FOOTNOTE_Y = 632
# Both levels
BOTTOM_Y = 660                  # Back / previous / next buttons
BACK_BUTTON = (24, BOTTOM_Y, 150, 46)
PREV_BUTTON = (WINDOW_WIDTH // 2 - 230, BOTTOM_Y, 220, 46)
NEXT_BUTTON = (WINDOW_WIDTH // 2 + 10, BOTTOM_Y, 220, 46)
NAME_Y, TAGLINE_Y = 36, 72      # a page's title and tagline
PAGE_HINT = "Left / Right: other bots"
NUMBER_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}


def card_rect(index):
    # The overview card for the bot at this index
    return pygame.Rect(CARD_MARGIN + index * (CARD_WIDTH + CARD_GAP), CARD_TOP, CARD_WIDTH, CARD_HEIGHT)


class BotInfoScreen(Screen):
    # BOT_INFO: how each bot plays, bets and counts, in two levels.
    #   Overview      a card per bot: tagline, three one-liners, its edge, and "More info"
    #                 click a card / its button, or 1-4         that bot's page
    #                 Back / Backspace / Esc                     back to setup
    #   A bot's page  its full strategy chart, how it counts and bets, and its results (ui/bot_pages.py)
    #                 < / > buttons or Left / Right              the bot before / after
    #                 1-4                                        jump to a bot
    #                 Back / Backspace / Esc                     back to the overview
    title = "How the bots work"

    def __init__(self, app):
        # The overview's More info buttons, and the page buttons; `selected` = the open page's index or None
        super().__init__(app)
        self.selected = None
        self.back = Button(BACK_BUTTON, "Back")
        self.prev = Button(PREV_BUTTON, "")
        self.next = Button(NEXT_BUTTON, "")
        self.more = [Button((r.left + CARD_PADDING, r.bottom - CARD_PADDING - MORE_HEIGHT,
                             r.width - 2 * CARD_PADDING, MORE_HEIGHT), "More info")
                     for r in map(card_rect, range(len(KEYS)))]

    def enter(self):
        # Always opens on the overview
        super().enter()
        self.selected = None

    def open(self, index):
        # Shows a bot's page (wrapping around the ends) and names the page buttons after its neighbors
        self.selected = index % len(KEYS)
        self.prev.label = f"< {BOTS[KEYS[(self.selected - 1) % len(KEYS)]].strategy}"
        self.next.label = f"{BOTS[KEYS[(self.selected + 1) % len(KEYS)]].strategy} >"

    def go_back(self):
        # A page goes back to the overview, the overview to setup
        if self.selected is None:
            self.app.change_state(SETUP)
        else:
            self.selected = None

    def handle_event(self, event):
        # Back on either level; 1-4 open a page; the overview's cards open pages, a page steps to its neighbors
        keydown = event.type == pygame.KEYDOWN
        if self.back.is_clicked(event) or (keydown and event.key == pygame.K_BACKSPACE):
            self.go_back()
        elif keydown and event.key in NUMBER_KEYS and NUMBER_KEYS[event.key] < len(KEYS):
            self.open(NUMBER_KEYS[event.key])
        elif self.selected is None:
            left_click = event.type == pygame.MOUSEBUTTONDOWN and getattr(event, "button", 1) == 1
            for index in range(len(KEYS)):
                if (left_click and card_rect(index).collidepoint(event.pos)) or self.more[index].is_clicked(event):
                    self.open(index)
                    break
        elif self.prev.is_clicked(event) or (keydown and event.key == pygame.K_LEFT):
            self.open(self.selected - 1)
        elif self.next.is_clicked(event) or (keydown and event.key == pygame.K_RIGHT):
            self.open(self.selected + 1)

    def draw(self, surface):
        # The overview, or the open bot's page
        mouse = self.app.mouse_pos()
        if self.selected is None:
            super().draw(surface)
            self.draw_overview(surface, mouse)
        else:
            surface.fill(FELT_GREEN)
            key = KEYS[self.selected]
            draw_text(surface, BOTS[key].strategy, (WINDOW_WIDTH // 2, NAME_Y), TEXT_SIZE + 16, GOLD, center=True)
            draw_text(surface, BOT_PAGES[key]["tagline"], (WINDOW_WIDTH // 2, TAGLINE_Y), BODY_SIZE, GRAY,
                      center=True)
            draw_bot_page(surface, key, BOT_PAGES[key])
            self.prev.draw(surface, mouse)
            self.next.draw(surface, mouse)
            hint_width = text_size(PAGE_HINT, CAPTION_SIZE)[0]
            draw_text(surface, PAGE_HINT, (WINDOW_WIDTH - 24 - hint_width, BOTTOM_Y + 15), CAPTION_SIZE, GRAY)
        self.back.draw(surface, mouse)

    def draw_overview(self, surface, mouse):
        # A card per bot: number key, name, tagline, Plays / Bets / Counts, edge, More info
        for index, key in enumerate(KEYS):
            page = BOT_PAGES[key]
            card = card_rect(index)
            draw_rect(surface, CARD_HOVER if card.collidepoint(mouse) else FELT_DARK, card, border_radius=PANEL_RADIUS)
            draw_keycap(surface, str(index + 1), card.right - CARD_PADDING - 22, card.top + 14)
            left, width = card.left + CARD_PADDING, card.width - 2 * CARD_PADDING
            draw_text(surface, BOTS[key].strategy, (card.centerx, card.top + 32), TEXT_SIZE + 4, GOLD, center=True)
            draw_text(surface, page["tagline"], (card.centerx, card.top + 66), BODY_SIZE, WHITE, center=True)
            y = card.top + 100
            for heading, field in (("Plays", "plays"), ("Bets", "bets"), ("Counts", "counting")):
                draw_text(surface, heading, (left, y), CAPTION_SIZE, GOLD)
                y = draw_paragraph(surface, page[field], (left, y + 20), BODY_SIZE, WHITE, width) + 14
            edge_y = card.bottom - EDGE_FROM_BOTTOM
            draw_text(surface, f"{page['edge']:+.2f}% edge", (card.centerx, edge_y), TEXT_SIZE,
                      GOLD if page["edge"] > 0 else RED, center=True)
            sign = "+" if page["per_100"] > 0 else "-"
            draw_text(surface, f"about {sign}${abs(page['per_100']):.0f} per 100 rounds", (card.centerx, edge_y + 28),
                      CAPTION_SIZE, GRAY, center=True)
            self.more[index].draw(surface, mouse)
        draw_text(surface, "Click a bot (or press 1-4) for its full chart, count and bets. "
                  "Edges: 1,000,000 simulated rounds each.", (WINDOW_WIDTH // 2, FOOTNOTE_Y), CAPTION_SIZE, GRAY,
                  center=True)
