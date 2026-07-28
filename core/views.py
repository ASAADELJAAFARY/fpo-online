from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .forms import AdminRegistrationForm, VerificationForm
from .models import VerificationCode
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
import json

def send_verification_email(request, user, purpose='registration'):
    code_obj = VerificationCode.generate_code(user, purpose)
    
    subject = f'Code de vérification FPO Admin - {purpose}'
    message = f'Votre code de vérification est : {code_obj.code}\nCe code est valide pour 10 minutes.'
    
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
        return True
    except Exception as e:
        # In development, if email fails, show the code in a message so the user can continue
        if settings.DEBUG:
            messages.warning(request, f"DÉBOGAGE : L'envoi d'email a échoué ({str(e)}). Votre code est : {code_obj.code}")
        else:
            messages.error(request, "Erreur lors de l'envoi de l'email de vérification. Veuillez contacter le support.")
        return False

def admin_register(request):
    if request.method == 'POST':
        form = AdminRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.username = form.cleaned_data.get('email')
            user.email = form.cleaned_data.get('email')
            full_name = form.cleaned_data.get('full_name').split(' ', 1)
            user.first_name = full_name[0]
            if len(full_name) > 1:
                user.last_name = full_name[1]
            user.set_password(form.cleaned_data.get('password'))
            user.is_staff = True
            user.is_superuser = True
            user.is_active = False
            user.save()

            # Send email and handle failure
            send_verification_email(request, user, 'registration')
            request.session['verification_user_id'] = user.id
            return redirect('admin_verify')
    else:
        form = AdminRegistrationForm()
    return render(request, 'core/admin_register.html', {'form': form})

def admin_verify(request):
    user_id = request.session.get('verification_user_id')
    if not user_id:
        return redirect('admin_register')

    user = User.objects.get(id=user_id)

    if request.method == 'POST':
        form = VerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data.get('code')
            verification = VerificationCode.objects.filter(user=user, code=code, purpose='registration', is_used=False).first()

            if verification and verification.is_valid():
                verification.is_used = True
                verification.save()
                user.is_active = True
                user.save()
                del request.session['verification_user_id']
                messages.success(request, 'Votre compte a été créé et vérifié avec succès. Vous pouvez maintenant vous connecter.')
                return redirect('admin:login')
            else:
                messages.error(request, 'Code invalide ou expiré.')
    else:
        form = VerificationForm()

    return render(request, 'core/admin_verify.html', {'form': form, 'user_email': user.email})

@login_required
@require_POST
def send_action_code(request):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    success = send_verification_email(request, request.user, 'action')
    if success:
        return JsonResponse({'success': True, 'message': 'Code envoyé à votre email.'})
    else:
        return JsonResponse({'success': False, 'message': 'Échec de l\'envoi. Vérifiez que votre compte administrateur possède une adresse email valide.'})

@login_required
@require_POST
def verify_action_code(request):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    data = json.loads(request.body)
    code = data.get('code')
    
    verification = VerificationCode.objects.filter(
        user=request.user, code=code, purpose='action', is_used=False
    ).first()
    
    if verification and verification.is_valid():
        verification.is_used = True
        verification.save()
        # Mark the action as verified in session
        request.session['action_verified'] = True
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'message': 'Code invalide ou expiré.'})

def home(request):
    return render(request, 'core/home.html')

def about(request):
    return render(request, 'core/about.html')

def contact(request):
    return render(request, 'core/contact.html')
