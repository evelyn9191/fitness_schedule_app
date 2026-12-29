import datetime
import re
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup
import logging

from helpers import get_next_schedule_start_date

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SCHEDULE_URL = "https://booking.reservanto.cz/Modal/?id=10578&lId=10469"
GYM = "Profitko"
IGNORED_LESSONS = [
    "ČLEN REGISTRACE", "Seznamovačka", "Team kondička", "Kondička", "Silovka", "Skills"
]


def get_schedule():
    print(f"Getting schedule from {GYM}...")
    parse_from = get_next_schedule_start_date(GYM)
    if not parse_from:
        return []

    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Origin': 'https://booking.reservanto.cz',
        'X-Requested-With': 'XMLHttpRequest',
        'Referer': SCHEDULE_URL,
    })

    response = session.get(SCHEDULE_URL)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    form_data = {}
    for input_tag in soup.select('#BookingModel input[type="hidden"]'):
        if input_tag.get('name') and input_tag.has_attr('value'):
            form_data[input_tag['name']] = input_tag['value']

    all_schedules = []
    monday = parse_from - datetime.timedelta(days=parse_from.weekday())

    for week_offset in [0, 1, 2]:
        week_start = monday + datetime.timedelta(weeks=week_offset)
        form_data.update({
            'BookingTimeViewModel.DateTimeFrom': datetime.datetime.combine(
                week_start, datetime.time.min, ZoneInfo('Europe/Prague')
            ).isoformat(),
            'BookingTimeViewModel.DateTimeToSetter': '',
            'BookingTimeViewModel.LastMondayDay': str(week_start.day),
            'BookingTimeViewModel.LastMondayMonth': str(week_start.month),
            'BookingTimeViewModel.LastMondayYear': str(week_start.year),
            'BookingTimeViewModel.LastSelectedDate': week_start.strftime('%d.%m.%Y'),
        })

        headers = session.headers.copy()
        headers['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8'
        response = session.post(
            'https://booking.reservanto.cz/Classes/Step2_Calendar',
            headers=headers,
            data=form_data
        )
        response.raise_for_status()

        week_schedule = parse_schedule(response.text, week_start)
        filtered_schedule = []
        for day in week_schedule:
            try:
                day_date = datetime.datetime.strptime(day['date'], '%d.%m.%Y').date()
                if day_date >= parse_from:
                    filtered_schedule.append(day)
            except (ValueError, KeyError) as e:
                print(f"Error processing day {day.get('date', 'unknown')}: {e}")
                continue

        all_schedules.extend(filtered_schedule)

        import time
        time.sleep(1)

    return all_schedules


def parse_schedule(html, week_start):
    soup = BeautifulSoup(html, 'html.parser')
    days = []
    for group in soup.select('.appointment-list-group'):
        header = group.select_one('.appointment-list-group-header span')
        date_match = re.search(r'(\d{1,2})\.\s*(\d{1,2})\.', header.get_text(strip=True) if header else '')
        if not date_match:
            continue

        day, month = map(int, date_match.groups())
        year = week_start.year + (1 if month < week_start.month else 0)
        try:
            date = datetime.date(year, month, day).strftime('%d.%m.%Y')
        except ValueError:
            continue

        lessons = []
        for appointment in group.select('.appointment-list-group-appointment'):
            time_element = appointment.select_one('.appointment-list-group-appointment-time')
            info = appointment.select_one('.appointment-list-group-appointment-info')
            name_element = info.select_one('h4') if info else None
            if not time_element or not name_element:
                continue

            class_name = name_element.get_text(strip=True)
            if class_name in IGNORED_LESSONS:
                continue

            try:
                start = datetime.datetime.strptime(time_element.get_text(strip=True), '%H:%M')
            except ValueError:
                continue

            duration_element = appointment.select_one('.appointment-list-group-appointment-right-pane div')
            duration_text = duration_element.get_text(strip=True) if duration_element else ''
            duration = sum(
                int(amount) * (60 if unit.lower() == 'h' else 1)
                for amount, unit in re.findall(r'(\d+)\s*([hm])', duration_text, re.IGNORECASE)
            )
            end = start + datetime.timedelta(minutes=duration)

            trainer_element = next(
                (element for element in info.find_all('div', recursive=False)
                 if 'appointment-list-group-appointment-availability' not in element.get('class', [])),
                None,
            )
            availability = info.select_one('.appointment-list-group-appointment-availability')
            lessons.append({
                'name': class_name,
                'time': f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}",
                'trainer': trainer_element.get_text(strip=True) if trainer_element else '',
                'spots': availability.get_text(strip=True) if availability else 'unknown',
            })

        if lessons:
            days.append({'date': date, 'gym': GYM, 'lessons': lessons})

    return days
