from collections import Counter
from datetime import datetime

# 4- using the requests library
import requests
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

# 5- model that stores data in the database
from .forms import SaveEventForm, SavedEventForm
from .models import SavedEvent

API_KEY = 'Gj8nhuPmwwWOkQAGCuHoZOrRteOEZtea'
API_URL = 'https://app.ticketmaster.com/discovery/v2/events.json'


# ---------------------------------------------------------------------------
# Search requirement 4
# ---------------------------------------------------------------------------

def index(request):
    genre = request.GET.get('genre', '').strip()
    city = request.GET.get('city', '').strip()
    context = {'genre': genre, 'city': city}

    # the form has not been submitted yet, so only show the search form
    if 'genre' not in request.GET and 'city' not in request.GET:
        return render(request, 'ticketmaster/index.html', context)

    if not genre:
        messages.error(request, 'Search term cannot be empty. Please enter a search term.')
        return render(request, 'ticketmaster/index.html', context)
    if not city:
        messages.error(request, 'City cannot be empty. Please enter a city.')
        return render(request, 'ticketmaster/index.html', context)

    # 4- call get_events to get the data from the Ticketmaster API uses requests
    data = get_events(genre, city)

    if data is None:
        messages.error(request, 'Something went wrong connecting to Ticketmaster. Please try again.')
        return render(request, 'ticketmaster/index.html', context)

    # 4- turn the API data into a list with one dictionary per event,
    # index.html can then show every event in a Bootstrap card
    raw_events = data.get('_embedded', {}).get('events', [])
    event_list = [parse_event(event) for event in raw_events]

    # 6- find out which of these events this visitor already saved, so the card can show "Saved"
    saved_ids = set(saved_events_for(request).values_list('event_id', flat=True))
    for event in event_list:
        event['is_saved'] = event['id'] in saved_ids

    context.update({
        'events': event_list,
        'event_count': len(event_list),
        'searched': True,
    })
    return render(request, 'ticketmaster/index.html', context)


def get_events(genre, city):
    try:

        params = {
            'classificationName': genre,
            'city': city,
            'sort': 'date,asc',
            'apikey': API_KEY,
        }

        # 4- send a GET request to the Ticketmaster API using requests
        response = requests.get(API_URL, params=params, timeout=10)

        response.raise_for_status()
        data = response.json()

        return data
    except (requests.exceptions.RequestException, ValueError) as e:
        print(f"Request failed: {e}")

        return None


def parse_event(event):
    """Pull the pieces the cards need out of one event from the API.
    .get() is used everywhere because the API leaves fields out for some events
    (no venue, no images, no start time...), and one missing field should not break the page."""
    venues = event.get('_embedded', {}).get('venues') or [{}]
    venue = venues[0]
    start = event.get('dates', {}).get('start', {})

    date = None
    local_date = start.get('localDate')
    if local_date:
        try:
            date = datetime.strptime(local_date, '%Y-%m-%d').date()
        except ValueError:
            date = None

    return {
        'id': event.get('id', ''),
        'name': event.get('name', 'Untitled event'),
        'image_url': get_best_image(event.get('images', [])),
        'date': date,
        'time': format_time(start.get('localTime')),
        'venue_name': venue.get('name', ''),
        'address': venue.get('address', {}).get('line1', ''),
        'city': venue.get('city', {}).get('name', ''),
        'state': venue.get('state', {}).get('name', ''),
        'ticket_link': event.get('url', ''),
    }


def get_best_image(images):
    if not images:
        return ''

    best_image = images[0]

    for image in images[1:]:
        if image.get('width', 0) * image.get('height', 0) > best_image.get('width', 0) * best_image.get('height', 0):
            best_image = image

    return best_image.get('url', '')


def format_time(time_string):
    if not time_string:
        return ''

    parts = time_string.split(':')
    hours = int(parts[0])
    minutes = parts[1]

    am_or_pm = 'AM'
    if hours >= 12:
        am_or_pm = 'PM'

    hours = hours % 12
    if hours == 0:
        hours = 12

    return f'{hours}:{minutes} {am_or_pm}'


# ---------------------------------------------------------------------------
# Saved events: CRUD requirements 5 and 6
# ---------------------------------------------------------------------------

def get_owner_key(request, create=False):
    """Each browser gets its own saved list through its session key (there are no user accounts)."""
    key = request.session.session_key
    if key is None and create:
        request.session.create()
        key = request.session.session_key
    return key


def saved_events_for(request):
    """Only the saved events that belong to this visitor."""
    key = get_owner_key(request)
    if key is None:
        return SavedEvent.objects.none()
    return SavedEvent.objects.filter(session_key=key)


def get_safe_next(request, fallback):
    """Where to go after an action. Only addresses on this site are allowed."""
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return next_url
    return reverse(fallback)


# 6- CREATE: the "Save" button on a search result card
@require_POST
def save_event(request):
    next_url = get_safe_next(request, 'ticketmaster-index')
    form = SaveEventForm(request.POST)

    if not form.is_valid():
        messages.error(request, 'Sorry, that event could not be saved.')
        return HttpResponseRedirect(next_url)

    details = form.cleaned_data
    saved, created = SavedEvent.objects.get_or_create(
        session_key=get_owner_key(request, create=True),
        event_id=details['event_id'],
        defaults={field: value for field, value in details.items() if field != 'event_id'},
    )

    if created:
        messages.success(request, f'Saved "{saved.name}" to your events.')
    else:
        messages.info(request, f'"{saved.name}" is already in your saved events.')
    return HttpResponseRedirect(next_url)


# 6- READ: list of everything this visitor saved (can be filtered by status)
def saved_list(request):
    all_saved = saved_events_for(request)

    status = request.GET.get('status', '')
    if status in SavedEvent.Status.values:
        events = all_saved.filter(status=status)
    else:
        status = ''
        events = all_saved

    # the filter tabs at the top, each with how many events it holds
    counts = Counter(all_saved.values_list('status', flat=True))
    tabs = [{'value': '', 'label': 'All', 'count': all_saved.count()}]
    for value, label in SavedEvent.Status.choices:
        tabs.append({'value': value, 'label': label, 'count': counts.get(value, 0)})

    context = {
        'events': events,
        'tabs': tabs,
        'active_status': status,
        'total': all_saved.count(),
    }
    return render(request, 'ticketmaster/saved_list.html', context)


# 6- UPDATE: change the status, number of tickets and notes of a saved event
def edit_saved(request, pk):
    saved = get_object_or_404(saved_events_for(request), pk=pk)

    if request.method == 'POST':
        form = SavedEventForm(request.POST, instance=saved)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated "{saved.name}".')
            return redirect('saved-list')
    else:
        form = SavedEventForm(instance=saved)

    return render(request, 'ticketmaster/saved_form.html', {'form': form, 'event': saved})


# 6- DELETE: remove a saved event (asks for confirmation first)
def delete_saved(request, pk):
    saved = get_object_or_404(saved_events_for(request), pk=pk)

    if request.method == 'POST':
        name = saved.name
        saved.delete()
        messages.success(request, f'Removed "{name}" from your saved events.')
        return redirect('saved-list')

    return render(request, 'ticketmaster/saved_confirm_delete.html', {'event': saved})
