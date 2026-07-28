from django.shortcuts import render
from django.utils import timezone
from .models import Event
import json


def calendar_view(request):
    now = timezone.now()
    licence_events = Event.objects.filter(level='licence').order_by('date')
    master_events = Event.objects.filter(level='master').order_by('date')

    # Serialize events for JavaScript countdown
    def serialize_events(events):
        result = []
        for e in events:
            result.append({
                'id': e.id,
                'title': e.title,
                'event_type': e.get_event_type_display(),
                'date': e.date.isoformat(),
                'description': e.description,
                'is_past': e.is_past(),
            })
        return result

    context = {
        'licence_events': licence_events,
        'master_events': master_events,
        'licence_events_json': json.dumps(serialize_events(licence_events)),
        'master_events_json': json.dumps(serialize_events(master_events)),
    }
    return render(request, 'calendrier/calendar.html', context)
