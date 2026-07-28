from django.contrib import admin
from .models import Filiere, Semester, Module, Document
from core.admin import SecureAdminMixin


class SemesterInline(admin.TabularInline):
    model = Semester
    extra = 1


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 1


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 1


@admin.register(Filiere)
class FiliereAdmin(SecureAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'level', 'icon')
    list_filter = ('level',)
    search_fields = ('name',)
    inlines = [SemesterInline]


@admin.register(Semester)
class SemesterAdmin(SecureAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'filiere', 'order')
    list_filter = ('filiere__level', 'filiere')
    search_fields = ('name', 'filiere__name')
    inlines = [ModuleInline]


@admin.register(Module)
class ModuleAdmin(SecureAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'semester', 'semester__filiere')
    list_filter = ('semester__filiere__level', 'semester__filiere')
    search_fields = ('name', 'semester__name')
    inlines = [DocumentInline]

    def semester__filiere(self, obj):
        return obj.semester.filiere.name
    semester__filiere.short_description = 'Filière'


@admin.register(Document)
class DocumentAdmin(SecureAdminMixin, admin.ModelAdmin):
    list_display = ('title', 'doc_type', 'module', 'created_at')
    list_filter = ('doc_type', 'module__semester__filiere__level', 'module__semester__filiere')
    search_fields = ('title', 'module__name')
    date_hierarchy = 'created_at'
