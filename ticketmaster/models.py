from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


# 5- model that stores data in the database
# A SavedEvent is an event a visitor wants to keep track of.
# The event details (name, venue, date...) are copied from the Ticketmaster API when the
# event is saved, and the person adds their own details (status, tickets, note).
#
# 6- This model is the CRUD operations work on:
#    Create - save an event from the search results
#    Read   - "Saved Events" page
#    Update - change the status / number of tickets / note
#    Delete - remove an event from the list
class SavedEvent(models.Model):

    class Status(models.TextChoices):
        INTERESTED = 'interested', 'Interested'
        GOING = 'going', 'Going'
        BOUGHT = 'bought', 'Tickets bought'

    # Who owns this row. There are no accounts in this app, so each browser gets its own
    # list through Django's session key (visitors can't see or change each other's events).
    session_key = models.CharField(max_length=40, db_index=True)

    # ---- copied from the Ticketmaster API ----
    # field names match the keys used for the search results, so one card template works for both
    event_id = models.CharField(max_length=64)
    name = models.CharField(max_length=255)
    image_url = models.URLField(max_length=500, blank=True)
    date = models.DateField(null=True, blank=True)
    time = models.CharField(max_length=20, blank=True)
    venue_name = models.CharField(max_length=255, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    ticket_link = models.URLField(max_length=500)

    # ---- what Update changes what the person fills in ----
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INTERESTED)
    tickets_wanted = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
    )
    note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # soonest event first events without a date go to the bottom
        ordering = [models.F('date').asc(nulls_last=True), 'name']
        constraints = [
            # the same event can't be saved twice by the same person
            models.UniqueConstraint(fields=['session_key', 'event_id'], name='unique_saved_event_per_visitor'),
        ]

    def __str__(self):
        return f'{self.name} ({self.get_status_display()})'

    @property
    def badge_class(self):
        # Bootstrap color for the status badge on the card
        return {
            self.Status.INTERESTED: 'text-bg-secondary',
            self.Status.GOING: 'text-bg-primary',
            self.Status.BOUGHT: 'text-bg-success',
        }[self.status]
