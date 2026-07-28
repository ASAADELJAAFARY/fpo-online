from django.db import models


class Filiere(models.Model):
    LEVEL_CHOICES = [
        ('licence', 'Licence'),
        ('master', 'Master'),
    ]
    name = models.CharField(max_length=200, verbose_name="Nom de la filière")
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, verbose_name="Niveau")
    description = models.TextField(blank=True, verbose_name="Description")
    icon = models.CharField(max_length=50, blank=True, default='📚', verbose_name="Icône")
    

    class Meta:
        verbose_name = "Filière"
        verbose_name_plural = "Filières"
        ordering = ['level', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_level_display()})"


class Semester(models.Model):
    name = models.CharField(max_length=50, verbose_name="Nom du semestre")
    filiere = models.ForeignKey(Filiere, related_name='semesters', on_delete=models.CASCADE, verbose_name="Filière")
    order = models.IntegerField(default=1, verbose_name="Ordre")

    class Meta:
        verbose_name = "Semestre"
        verbose_name_plural = "Semestres"
        ordering = ['order']

    def __str__(self):
        return f"{self.name} — {self.filiere.name}"


class Module(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nom du module")
    semester = models.ForeignKey(Semester, related_name='modules', on_delete=models.CASCADE, verbose_name="Semestre")
    description = models.TextField(blank=True, verbose_name="Description")

    class Meta:
        verbose_name = "Module"
        verbose_name_plural = "Modules"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} — {self.semester.name}"


class Document(models.Model):
    DOC_TYPES = [
        ('cours', 'Cours'),
        ('td', 'TD'),
        ('tp', 'TP'),
        ('examen', 'Examen'),
    ]
    DOC_ICONS = {
       'cours': '📘',
        'td': '📄',
        'tp': '🧪',
        'examen': '📝',
    }
    title = models.CharField(max_length=255, verbose_name="Titre")
    module = models.ForeignKey(Module, related_name='documents', on_delete=models.CASCADE, verbose_name="Module")
    doc_type = models.CharField(max_length=20, choices=DOC_TYPES, verbose_name="Type")
    file = models.FileField(upload_to='documents/', verbose_name="Fichier")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")

    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-created_at']

    def icon(self):
        return self.DOC_ICONS.get(self.doc_type,'📄')

    def __str__(self):
        return f"[{self.get_doc_type_display()}] {self.title} — {self.module.name}"
