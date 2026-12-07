from django import forms

from .models import SavedEvent


# 6- (C)Create: checks the event details that come from a "Save" button on a search result card.
# (the card sends them in hidden inputs, this form makes sure they are valid before saving)
class SaveEventForm(forms.ModelForm):
    class Meta:
        model = SavedEvent
        fields = ['event_id', 'name', 'image_url', 'date', 'time', 'venue_name',
                  'address', 'city', 'state', 'ticket_link']


# 6- (U)Update: the only things a visitor can change on a saved event
class SavedEventForm(forms.ModelForm):
    class Meta:
        model = SavedEvent
        fields = ['status', 'tickets_wanted', 'note']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'tickets_wanted': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
            'note': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 4,
                'placeholder': 'e.g. Section 102, bringing Sam, parking pass needed',
            }),
        }
        labels = {
            'tickets_wanted': 'Number of tickets',
            'note': 'My notes',
        }
