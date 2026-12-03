import math

from blackjack.constants import STARTING_BANKROLL
from blackjack.ui.draw import draw_text, line as draw_line, lines as draw_lines, rect as draw_rect, text_size
from blackjack.ui.settings import FELT_DARK, GOLD, GRAY, SMALL_SIZE, TEXT_SIZE

# Expected vs actual chart (BJ-62), shared by the summary screen and Simulation mode. Each series is one seat:
# its actual money after every round as a solid line (pygame.draw.lines) and its expected money (start +
# the running total of bet x edge, Player.ev_history) as a dashed line in the same color. The gap between
# the two is luck; where the dashed line itself heads is skill (betting more when the edge is up).
#
# A series is a dict: {"color": (r, g, b), "actual": [...], "expected": [...], "width": 2}, both lists one
# value per point, evenly spaced left to right. The x-axis labels say what a point is (a round, or every
# 200th round in a simulation).

DASH_ON, DASH_OFF = 10, 7       # dashed line: drawn / gap lengths, canvas units
LEGEND = "solid = actual · dashed = expected (bet × edge)"
NICE_STEPS = (1, 2, 5)          # y-axis steps are one of these x a power of 10


def chart_range(histories, baseline=STARTING_BANKROLL, step=100, floor: int | None = 0):
    # (lowest, highest) value the y axis covers: every value plus the baseline, rounded out to `step`,
    # never a zero-height range. floor = the lowest it may go (None = no limit, e.g. a net that's negative)
    values = [value for history in histories for value in history] + [baseline]
    low = math.floor(min(values) / step) * step
    if floor is not None:
        low = max(floor, low)
    high = math.ceil(max(values) / step) * step
    return low, max(high, low + step)


def nice_step(histories, baseline=0):
    # A round step for the y axis that fits the data: the biggest 1, 2 or 5 x a power of 10 that's at most
    # a quarter of the spread, so rounding out adds little (e.g. -$3,400 to +$5,100 -> $2,000)
    values = [value for history in histories for value in history] + [baseline]
    quarter = (max(values) - min(values)) / 4
    if quarter < 1:
        return 1
    power = 10 ** math.floor(math.log10(quarter))
    return max(m * power for m in NICE_STEPS if m * power <= quarter)


def chart_points(history, rect, rounds, low, high):
    # Values -> pixel points in rect. Point 0 is the left edge and point `rounds` the right edge; low is
    # the bottom edge and high the top
    step = rect.width / max(rounds, 1)
    return [(round(rect.left + i * step), round(rect.bottom - (value - low) / (high - low) * rect.height))
            for i, value in enumerate(history)]


def dash_runs(points, on=DASH_ON, off=DASH_OFF):
    # Splits a line through `points` into the pieces a dashed line draws: `on` long, then an `off` gap,
    # cutting segments where a dash starts or ends. Each piece is a list of 2+ points
    runs, current = [], []
    drawing, left = True, on                # drawing a dash (or a gap), and how much of it is left
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        done = 0.0
        if drawing and not current:
            current = [(x1, y1)]
        while length - done > left:
            done += left
            point = (x1 + (x2 - x1) * done / length, y1 + (y2 - y1) * done / length)
            if drawing:
                runs.append(current + [point])
                current = []
            else:
                current = [point]
            drawing = not drawing
            left = on if drawing else off
        left -= length - done
        if drawing:
            current.append((x2, y2))
    if len(current) >= 2:
        runs.append(current)
    return runs


def draw_right_aligned(surface, text, right, top, size, color):
    # Text whose right edge is at x = right
    width = text_size(text, size)[0]
    draw_text(surface, text, (right - width, top), size, color)


def money_label(value):
    # $1,200 / -$300 for the y axis
    return f"{'-' if value < 0 else ''}${abs(value):,.0f}"


def draw_ev_chart(surface, panel, chart, series, title, baseline, end_label, step=100, floor: int | None = 0):
    # The panel, its title and legend, axes with the low / high / baseline values, a dotted line at the
    # baseline (the start), then every series: dashed expected lines first, solid actual lines on top.
    # end_label names the right edge, e.g. 'round 12'. Returns False (and says so) if there's nothing to draw
    draw_rect(surface, FELT_DARK, panel, border_radius=12)
    draw_text(surface, title, (panel.left + 16, panel.top + 10), SMALL_SIZE, GOLD)
    rounds = max((len(s["actual"]) for s in series), default=0) - 1
    if rounds < 1:
        draw_text(surface, "Play a round to see the chart", chart.center, TEXT_SIZE, GRAY, center=True)
        return False
    draw_text(surface, LEGEND, (panel.centerx, panel.top + 10), SMALL_SIZE, GRAY, center=True)
    histories = [s["actual"] for s in series] + [s["expected"] for s in series]
    low, high = chart_range(histories, baseline, step, floor)

    draw_line(surface, GRAY, chart.bottomleft, chart.bottomright, 1)
    draw_line(surface, GRAY, chart.bottomleft, chart.topleft, 1)
    base_y = chart_points([baseline], chart, rounds, low, high)[0][1]
    for x in range(chart.left, chart.right, 12):
        draw_line(surface, GRAY, (x, base_y), (min(x + 6, chart.right), base_y), 1)
    line_height = text_size("$", SMALL_SIZE)[1]
    labels = {high: chart.top, low: chart.bottom}
    if min(abs(base_y - chart.top), abs(base_y - chart.bottom)) >= line_height:   # only if it won't overlap
        labels[baseline] = base_y
    for value, y in labels.items():
        draw_right_aligned(surface, money_label(value), chart.left - 8, y - line_height / 2, SMALL_SIZE, GRAY)
    draw_text(surface, "round 0", (chart.left, chart.bottom + 6), SMALL_SIZE, GRAY)
    draw_right_aligned(surface, end_label, chart.right, chart.bottom + 6, SMALL_SIZE, GRAY)

    for s in series:
        for run in dash_runs(chart_points(s["expected"], chart, rounds, low, high)):
            draw_lines(surface, s["color"], False, run, 2)
    for s in series:
        points = chart_points(s["actual"], chart, rounds, low, high)
        if len(points) >= 2:
            draw_lines(surface, s["color"], False, points, s.get("width", 2))
    return True
