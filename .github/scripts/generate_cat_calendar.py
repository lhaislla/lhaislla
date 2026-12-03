import argparse
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


USERNAME = "lhaislla"
CONTRIBUTIONS_URL = f"https://github.com/users/{USERNAME}/contributions"
LEVEL_COLORS = ("#182236", "#1B3A5B", "#145DA0", "#00A8E8", "#00D9FF")
MONTHS_PT = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


class ContributionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.levels = {}

    def handle_starttag(self, tag, attrs):
        if tag != "td":
            return

        attributes = dict(attrs)
        raw_day = attributes.get("data-date")
        raw_level = attributes.get("data-level")
        if raw_day is None or raw_level is None:
            return

        day = date.fromisoformat(raw_day)
        level = int(raw_level)
        if level < 0 or level >= len(LEVEL_COLORS):
            raise ValueError(f"Unexpected contribution level {level} for {day}.")
        if day in self.levels:
            raise ValueError(f"Duplicate contribution date in GitHub response: {day}.")
        self.levels[day] = level


def fetch_contribution_levels():
    request = Request(
        CONTRIBUTIONS_URL,
        headers={"User-Agent": "lhaislla-profile-readme/1.0"},
    )
    with urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8")

    parser = ContributionParser()
    parser.feed(page)
    if len(parser.levels) < 300:
        raise ValueError(f"Expected a full year of contribution data; received {len(parser.levels)} days.")
    return parser.levels


def render_calendar(levels):
    first_day = min(levels)
    last_day = max(levels)
    start_day = first_day - timedelta(days=(first_day.weekday() + 1) % 7)
    day_count = (last_day - start_day).days + 1
    week_count = (day_count + 6) // 7

    cell_size = 9
    cell_gap = 3
    cell_step = cell_size + cell_gap
    grid_x = 42
    grid_y = 58
    svg_width = max(760, grid_x + week_count * cell_step + 28)
    svg_height = 178

    cells = []
    route_points = []
    month_labels = []
    labeled_months = set()
    for offset in range(day_count):
        day = start_day + timedelta(days=offset)
        week = offset // 7
        weekday = offset % 7
        x = grid_x + week * cell_step
        y = grid_y + weekday * cell_step
        level = levels.get(day, 0)
        cells.append(
            f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
            f'rx="2.5" fill="{LEVEL_COLORS[level]}">'
            f"<title>{day.isoformat()} — nível de contribuição {level}</title></rect>"
        )
        route_points.append(f"{x + cell_size / 2:g},{y + cell_size / 2:g}")

        month_key = (day.year, day.month)
        if day.day <= 7 and month_key not in labeled_months:
            month_labels.append(
                f'<text x="{x}" y="48" class="month">{MONTHS_PT[day.month - 1]}</text>'
            )
            labeled_months.add(month_key)

    route = "M " + " L ".join(route_points)
    legend_y = grid_y + 7 * cell_step + 12
    legend = []
    legend_x = grid_x + 325
    for level, color in enumerate(LEVEL_COLORS):
        x = legend_x + level * 17
        legend.append(
            f'<rect x="{x}" y="{legend_y}" width="10" height="10" rx="2" fill="{color}" />'
        )

    weekday_labels = []
    for row, label in ((0, "dom"), (2, "ter"), (4, "qui"), (6, "sáb")):
        y = grid_y + row * cell_step + 8
        weekday_labels.append(f'<text x="8" y="{y}" class="weekday">{label}</text>')

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}" role="img" aria-labelledby="title description">
  <title id="title">O gatinho e o novelo das contribuições de Lhaíslla</title>
  <desc id="description">Calendário anual de contribuições do GitHub. Um gatinho animado persegue um novelo ao longo dos dias.</desc>
  <rect width="100%" height="100%" rx="16" fill="#0B1020" />
  <text x="24" y="25" class="heading">PIXEL QUEST: MINHAS CONTRIBUIÇÕES</text>
  <text x="24" y="41" class="subtitle">Meu gatinho em uma aventura pelo histórico do GitHub</text>
  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(month_labels)}
    {''.join(weekday_labels)}
    {''.join(cells)}
    <g>
      <animateMotion dur="64s" repeatCount="indefinite" path="{route}" begin="-4s" />
      <circle r="5.5" fill="#00D9FF" stroke="#B8F4FF" stroke-width="1" />
      <path d="M-3 -1 C-1 -5 1 3 3 -2 M-3 2 C-1 -2 1 6 3 1" fill="none" stroke="#145DA0" stroke-width="1" />
    </g>
    <g>
      <animateMotion dur="64s" repeatCount="indefinite" path="{route}" />
      <g fill="#00D9FF" stroke="#145DA0" stroke-width="1.2" stroke-linejoin="round">
        <path d="M-7 -2 L-9 -9 L-3 -5 Q0 -7 3 -5 L9 -9 L7 -2 Q9 5 0 7 Q-9 5 -7 -2Z" />
        <path d="M-7 -7 L-4 -5 M7 -7 L4 -5" fill="none" stroke="#B8F4FF" />
        <circle cx="-3" cy="0" r="0.8" fill="#0B1020" stroke="none" />
        <circle cx="3" cy="0" r="0.8" fill="#0B1020" stroke="none" />
        <path d="M-1 2 Q0 3 1 2 M-5 2 L-8 1 M-5 4 L-8 4 M5 2 L8 1 M5 4 L8 4" fill="none" stroke="#B8F4FF" stroke-width="0.7" />
      </g>
    </g>
    <text x="{legend_x - 39}" y="{legend_y + 9}" class="weekday">menos</text>
    {''.join(legend)}
    <text x="{legend_x + 89}" y="{legend_y + 9}" class="weekday">mais contribuições</text>
  </g>
  <style>
    .heading {{ fill: #EAF6FF; font-size: 15px; font-weight: 700; letter-spacing: 1.4px; }}
    .subtitle {{ fill: #B8C7E0; font-size: 11px; }}
    .month {{ fill: #B8C7E0; font-size: 9px; }}
    .weekday {{ fill: #B8C7E0; font-size: 8px; }}
  </style>
</svg>
"""


def main():
    argument_parser = argparse.ArgumentParser(description="Generate an animated cat contribution calendar.")
    argument_parser.add_argument("--output", type=Path, required=True, help="Path for the generated SVG.")
    args = argument_parser.parse_args()

    levels = fetch_contribution_levels()
    svg = render_calendar(levels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(f"Generated {args.output} with {len(levels)} contribution days.")


if __name__ == "__main__":
    main()
