import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ASSETS = Path('assets')
DAY = timedelta(days=1)


def write_card(filename, title, description, artwork, height):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{height}" viewBox="0 0 1080 {height}" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title)}</title>
  <desc id="desc">{escape(description)}</desc>
  <rect width="1080" height="{height}" fill="#101116"/>
  <g font-family="Segoe UI, Arial, sans-serif">{artwork}
  </g>
</svg>
'''
    (ASSETS / filename).write_text(svg, encoding='utf-8')


def metric_card(filename, title, metrics):
    panel_width = {2: 507, 3: 332}[len(metrics)]
    panels = []
    for index, (value, label) in enumerate(metrics):
        left = 24 + (panel_width + 18) * index
        panels.append(f'''
    <rect x="{left}" y="24" width="{panel_width}" height="136" fill="#151b2c" stroke="#36476c"/>
    <path d="M{left + 24} 47h27" stroke="#8babff" stroke-width="4"/>
    <text x="{left + 24}" y="98" fill="#ffffff" font-size="46" font-weight="800">{value:,}</text>
    <text x="{left + 24}" y="135" fill="#dee5f6" font-size="26">{escape(label)}</text>''')
    description = ', '.join(f'{label}: {value:,}' for value, label in metrics)
    write_card(filename, title, description, ''.join(panels), 184)


def calculate_streaks(active_dates, today):
    current = longest = run = 0
    previous = None
    for day in sorted(d for d in active_dates if d <= today):
        run = run + 1 if previous is not None and day - previous == DAY else 1
        longest = max(longest, run)
        previous = day
    if previous in (today, today - DAY):
        current = run
    return current, longest


def primary_languages(repositories):
    return Counter(repo['language'] for repo in repositories if not repo['fork'] and repo['language'])


def languages_card(totals):
    total_repositories = sum(totals.values())
    leaders = sorted(totals.items(), key=lambda item: (-item[1], item[0]))[:5]
    if not leaders or not total_repositories:
        message = 'No languages detected in public source repositories.'
        write_card('top-languages.svg', 'Top languages', message,
                   f'<text x="48" y="70" fill="#dee5f6" font-size="26">{message}</text>', 110)
        return

    height = 56 + 49 * len(leaders)
    rows = [f'<rect x="24" y="24" width="1032" height="{height - 48}" fill="#151b2c" stroke="#36476c"/>']
    descriptions = []
    for index, (language, count) in enumerate(leaders):
        y = 61 + 49 * index
        label = f"{count:,} {'repo' if count == 1 else 'repos'}"
        descriptions.append(f'{language}: {label}')
        rows.append(f'''
    <text x="48" y="{y + 8}" fill="#ffffff" font-size="26" font-weight="600">{escape(language)}</text>
    <rect x="420" y="{y - 6}" width="452" height="12" rx="6" fill="#283657"/>
    <rect x="420" y="{y - 6}" width="{452 * count / total_repositories:.2f}" height="12" rx="6" fill="#8babff"/>
    <text x="1032" y="{y + 8}" fill="#dee5f6" font-size="26" text-anchor="end">{label}</text>''')
    write_card('top-languages.svg', 'Top languages', ', '.join(descriptions), ''.join(rows), height)


def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    pages = json.loads((temp / 'public-repositories.json').read_text(encoding='utf-8'))
    repositories = [repo for page in pages for repo in page if not repo['private']]
    payload = json.loads((temp / 'contribution-calendar.json').read_text(encoding='utf-8'))
    calendar = payload['data']['user']['contributionsCollection']['contributionCalendar']
    active_dates = {
        date.fromisoformat(day['date'])
        for week in calendar['weeks']
        for day in week['contributionDays']
        if day['contributionCount'] > 0
    }

    metric_card('github-stats.svg', 'Public GitHub statistics', [
        (len(repositories), 'Public repositories'),
        (calendar['totalContributions'], 'Yearly contributions'),
        (len(active_dates), 'Yearly active days'),
    ])
    current, longest = calculate_streaks(active_dates, datetime.now(timezone.utc).date())
    metric_card('github-streak.svg', 'GitHub contribution streaks over the past year', [
        (current, 'Current streak · days'),
        (longest, 'Longest in past year · days'),
    ])
    languages_card(primary_languages(repositories))


if __name__ == '__main__':
    main()
