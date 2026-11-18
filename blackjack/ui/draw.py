# Drawing helpers shared by the screens. Text-only for now; BJ-23 adds drawn cards and hands.

SUIT_LETTERS = {"Spades": "S", "Hearts": "H", "Diamonds": "D", "Clubs": "C"}


def draw_text(surface, font, text, pos, color, center=False):
    # Draws one line of text at pos (top-left, or the middle if center=True); returns its rect
    image = font.render(text, True, color)
    rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
    surface.blit(image, rect)
    return rect


def card_label(card):
    # Short label, e.g. "KS", "10H" (letters, since suit symbols don't render in every font)
    return f"{card.rank}{SUIT_LETTERS[card.suit]}"


def hand_label(hand, hide_second=False):
    # e.g. "KS 7H = 17"; with hide_second (dealer's hole card) -> "KS ??"
    if hide_second and len(hand.cards) >= 2:
        return f"{card_label(hand.cards[0])} ??"
    if not hand.cards:
        return ""
    return " ".join(card_label(c) for c in hand.cards) + f" = {hand.get_value()}"
