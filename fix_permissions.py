import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fpo_project.settings')
django.setup()

from django.contrib.auth.models import User, Group, Permission

def setup_permissions():
    admin_email = 'asaad.eljaafary.97@edu.uiz.ac.ma'
    prof_email = 'mohamed.aitbrahim.86@edu.uiz.ac.ma'

    try:
        # 1. Fix Superuser status
        User.objects.all().update(is_superuser=False)
        
        admin_user = User.objects.get(email=admin_email)
        admin_user.is_superuser = True
        admin_user.is_staff = True
        admin_user.save()
        print(f"SUCCESS: {admin_email} is now the ONLY Superuser.")

        prof_user = User.objects.get(email=prof_email)
        prof_user.is_superuser = False
        prof_user.is_staff = True
        prof_user.save()
        print(f"SUCCESS: {prof_email} is no longer Superuser (restricted access).")

        # 2. Create Group for Professors
        prof_group, created = Group.objects.get_or_create(name='Professeurs')
        
        # Grant permissions for courses and calendrier
        permissions = Permission.objects.filter(
            content_type__app_label__in=['courses', 'calendrier']
        )
        prof_group.permissions.set(permissions)
        prof_user.groups.add(prof_group)
        print(f"SUCCESS: Group 'Professeurs' configured with access to courses and calendrier only.")

    except User.DoesNotExist as e:
        print(f"ERROR: User not found. {e}")
    except Exception as e:
        print(f"ERROR: Unexpected error: {e}")

if __name__ == "__main__":
    setup_permissions()
