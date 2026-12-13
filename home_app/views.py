from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from django.db.models import Count, Avg, Q
from projects_app.models import Project, Category, Proposal
from accounts_app.models import Profile
from .forms import ContactForm
from .models import ContactMessage

def home_view(request):
    total_projects = Project.objects.exclude(status='draft').count()
    total_freelancers = Profile.objects.filter(
        Q(role__role_type='freelancer') | Q(role__role_type='both')
    ).count()
    total_completed = Project.objects.filter(status='completed').count()
    total_clients = Profile.objects.filter(
        Q(role__role_type='client') | Q(role__role_type='both')
    ).count()

    categories = Category.objects.annotate(
        projects_count=Count('projects', filter=~Q(projects__status='draft'))
    ).order_by('-projects_count')[:8]

    latest_projects = Project.objects.filter(
        status='published'
    ).select_related('category', 'client').order_by('-created_at')[:6]

    top_freelancers = Profile.objects.select_related('user', 'role').prefetch_related('skills').filter(
        Q(role__role_type='freelancer') | Q(role__role_type='both'),
        rating__gt=0,
    ).order_by('-rating', '-total_projects')[:6]

    if not top_freelancers:
        top_freelancers = Profile.objects.select_related('user', 'role').prefetch_related('skills').filter(
            Q(role__role_type='freelancer') | Q(role__role_type='both')
        ).order_by('-total_projects')[:6]

    context = {
        'stats': {
            'projects': total_projects,
            'freelancers': total_freelancers,
            'completed': total_completed,
            'clients': total_clients,
        },
        'categories': categories,
        'latest_projects': latest_projects,
        'top_freelancers': top_freelancers,
    }
    return render(request, 'home_app/home.html', context)

def about_view(request):
    from django.contrib.auth.models import User
    from projects_app.models import Project
    from accounts_app.models import Profile
    
    stats = {
        'projects': Project.objects.exclude(status='draft').count(),
        'freelancers': Profile.objects.filter(
            role__role_type__in=['freelancer', 'both']
        ).count(),
        'completed': Project.objects.filter(status='completed').count(),
        'users': User.objects.count(),
    }
    
    return render(request, 'home_app/about.html', {'stats': stats})

def contact_view(request):
    if request.method == 'POST':
        form = ContactForm(request.POST, user=request.user)
        if form.is_valid():
            contact = form.save(commit=False)
            if request.user.is_authenticated:
                contact.user = request.user
            contact.save()

            from notifications_app.models import create_notification

            admins = User.objects.filter(is_superuser=True)
            for admin in admins:
                create_notification(
                    recipient=admin,
                    sender=request.user if request.user.is_authenticated else None,
                    notif_type='project_status_changed',
                    title='📩 پیام جدید از فرم تماس',
                    message=f'{contact.name} ({contact.email}): {contact.subject}',
                    link=reverse('admin:home_app_contactmessage_change', args=[contact.id]),
                )

            messages.success(
                request,
                '✅ پیام شما با موفقیت ارسال شد. به‌زودی با شما تماس می‌گیریم.'
            )
            return redirect('home_app:contact_view')
        else:
            messages.error(request, '⚠️ لطفاً خطاهای فرم را برطرف کنید.')
    else:
        form = ContactForm(user=request.user)

    return render(request, 'home_app/contact.html', {'form': form})
