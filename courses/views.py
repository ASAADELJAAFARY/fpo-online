from django.shortcuts import render, get_object_or_404
from .models import Filiere, Semester, Module, Document


def courses_home(request):
    licences = Filiere.objects.filter(level='licence')
    masters = Filiere.objects.filter(level='master')
    return render(request, 'courses/courses_home.html', {
        'licences': licences,
        'masters': masters,
    })


def filiere_detail(request, filiere_id):
    filiere = get_object_or_404(Filiere, id=filiere_id)
    semesters = filiere.semesters.all().order_by('order')
    return render(request, 'courses/filiere_detail.html', {
        'filiere': filiere,
        'semesters': semesters,
    })


def semester_detail(request, semester_id):
    semester = get_object_or_404(Semester, id=semester_id)
    modules = semester.modules.all()
    return render(request, 'courses/semester_detail.html', {
        'semester': semester,
        'modules': modules,
    })


def module_detail(request, module_id):
    module = get_object_or_404(Module, id=module_id)
    documents = module.documents.all()
    cours = documents.filter(doc_type='cours')
    tds = documents.filter(doc_type='td')
    tps = documents.filter(doc_type='tp')
    examens = documents.filter(doc_type='examen')
    return render(request, 'courses/module_detail.html', {
        'module': module,
        'cours': cours,
        'tds': tds,
        'tps': tps,
        'examens': examens,
    })
