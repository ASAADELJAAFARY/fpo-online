from django.db import models
from django.utils import timezone


class Event(models.Model):
    TYPE_CHOICES = [
        ('licence', 'Licence'),
        ('master', 'Master'),
    ]
    EVENT_TYPES = [
        ('examen', 'Examen'),
        ('resultats', 'Résultats'),
        ('autre', 'Autre'),
    ]
    level = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Niveau")
    title = models.CharField(max_length=255, verbose_name="Titre")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, verbose_name="Type d'événement")
    date = models.DateTimeField(verbose_name="Date et heure")
    description = models.TextField(blank=True, verbose_name="Description")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ['date']

    def is_past(self):
        return self.date < timezone.now()

    def __str__(self):
        return f"[{self.get_level_display()}] {self.title} — {self.date.strftime('%d/%m/%Y %H:%M')}"
