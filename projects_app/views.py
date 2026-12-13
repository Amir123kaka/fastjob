from django.shortcuts import render, redirect, get_object_or_404
from .models import Project, Category, Proposal
from django.db.models import Q, F
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import ProposalForm, ProjectForm
from .models import Proposal, Project
from django.db import transaction
from django.utils import timezone
from chat_app.models import ChatRoom
from notifications_app.models import create_notification
from django.urls import reverse
from accounts_app.models import Profile
from .models import Settlement
from .forms import SettlementForm
from django.conf import settings
from django.http import HttpResponseForbidden
from django.contrib.auth.models import User
from accounts_app.models import Profile, Role

def projects_list(request):
    all_projects = Project.objects.all().exclude(status='draft')

    search_query = request.GET.get('search', '').strip()

    if search_query:
        all_projects = all_projects.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    category_filter = request.GET.get('category', '')

    if category_filter:
        all_projects = all_projects.filter(category__id=category_filter)

    status_filter = request.GET.get('status', '')

    if status_filter:
        all_projects = all_projects.filter(status=status_filter)

    min_price_filter = request.GET.get('min_price', '')
    max_price_filter = request.GET.get('max_price', '')

    if min_price_filter:
        all_projects = all_projects.filter(max_price__gte=min_price_filter)

    if max_price_filter:
        all_projects = all_projects.filter(min_price__lte=max_price_filter)

    urgent_filter = request.GET.get('urgent', '')

    if urgent_filter == 'true':
        all_projects = all_projects.filter(is_urgent=True)

    sort_by = request.GET.get('sort', '-created_at')
    all_projects = all_projects.order_by(sort_by)

    categories = Category.objects.all()

    context = {
        'projects': all_projects,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_filter,
        'selected_status': status_filter,
        'selected_sort': sort_by,
        'min_price_filter': min_price_filter,
        'max_price_filter': max_price_filter,
        'urgent_filter': urgent_filter,
    }
    
    return render(request, "projects_app/project_list.html", context)

def project_detail(request, pk):
    project = get_object_or_404(Project, id=pk)

    return render(request, "projects_app/project_detail.html", {'project': project})

@login_required
def submit_proposal(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if Proposal.objects.filter(freelancer=request.user, project=project).exists():
        messages.warning(request, 'شما قبلا برای این پروژه پیشنهاد ثبت کرده اید')
        return redirect('projects_app:project_detail', pk=project.id)

    if project.client == request.user:
        messages.error(request, 'نمی‌توانید برای پروژه خودتان پیشنهاد ثبت کنید.')
        return redirect('projects_app:project_detail', pk=project.id)

    if request.method == 'POST':
        form = ProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.freelancer = request.user
            proposal.project = project
            proposal.save()

            create_notification(
                recipient=project.client,
                sender=request.user,
                notif_type='proposal_submitted',
                title='پیشنهاد جدید دریافت کردید',
                message=f'{request.user.username} برای پروژه «{project.title}» پیشنهاد ثبت کرد.',
                link=reverse('projects_app:project_proposals', args=[project.id]),
            )

            Project.objects.filter(id=project.id).update(
                proposals_count = project.proposals.count()
            )

            # project.proposals_count = project.proposals.count()
            # project.save(update_fields=['proposals_count', 'updated_at'])

            messages.success(request, 'پیشنهاد شما با موفقیت ثبت شد!')
            return redirect('projects_app:project_detail', pk=project.id)
    else:
        form = ProposalForm()

    return render(request, 'projects_app/submit_proposal.html', {'form': form, 'project': project})

@login_required
def project_proposals(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.client != request.user:
        messages.error(request, 'شما به این پروژه دسترسی ندارید')
        return redirect('projects_app:projects_list')
    
    proposals = project.proposals.select_related('freelancer').order_by('-created_at')

    status_filter = request.GET.get('status')

    if status_filter in ['pending', 'accepted', 'rejected']:
        proposals = proposals.filter(status=status_filter)

    counts = {
        'all': project.proposals.count(),
        'pending': project.proposals.filter(status='pending').count(),
        'accepted': project.proposals.filter(status='accepted').count(),
        'rejected': project.proposals.filter(status='rejected').count(),
    }

    return render(request, 'projects_app/project_proposals.html', {
        'project': project,
        'proposals': proposals,
        'counts': counts,
        'current_filter': status_filter or 'all',
    })

@login_required
@transaction.atomic
def accept_proposal(request, proposal_id):
    proposal = get_object_or_404(
        Proposal.objects.select_related('project', 'freelancer'),
        id=proposal_id
    )
    project = proposal.project

    if project.client != request.user:
        messages.error(request, 'شما اجازه این کار را ندارید.')
        return redirect('projects_app:project_list')

    if project.proposals.filter(status='accepted').exists():
        messages.warning(request, 'این پروژه قبلاً فریلنسر انتخاب کرده است.')
        return redirect('projects_app:project_proposals', project_id=project.id)

    project.freelancer = proposal.freelancer
    project.status = 'in_progress'
    project.save()

    proposal.status = 'accepted'
    proposal.responded_at = timezone.now()
    proposal.save()

    ChatRoom.objects.get_or_create(
        project=project,
        defaults={
            'client': project.client,
            'freelancer': proposal.freelancer,
        }
    )

    create_notification(
        recipient=proposal.freelancer,
        sender=request.user,
        notif_type='proposal_accepted',
        title='پیشنهاد شما پذیرفته شد 🎉',
        message=f'پیشنهاد شما برای پروژه «{project.title}» پذیرفته شد.',
        link=reverse('projects_app:project_detail', args=[project.id]),
    )

    other_proposals = project.proposals.exclude(id=proposal.id).filter(status='pending')
    for other in other_proposals:
        create_notification(
            recipient=other.freelancer,
            sender=request.user,
            notif_type='proposal_rejected',
            title='پیشنهاد شما رد شد',
            message=f'پیشنهاد شما برای پروژه «{project.title}» پذیرفته نشد. فریلنسر دیگری انتخاب شد.',
            link=reverse('projects_app:project_detail', args=[project.id]),
        )

    project.proposals.exclude(id=proposal.id).filter(status='pending').update(
        status='rejected',
        responded_at=timezone.now(),
        reject_reason='پروژه به فریلنسر دیگری سپرده شد.'
    )

    messages.success(request, f'پیشنهاد {proposal.freelancer.username} با موفقیت پذیرفته شد.')
    return redirect('projects_app:project_proposals', project_id=project.id)

@login_required
def reject_proposal(request, proposal_id):
    proposal = get_object_or_404(
        Proposal.objects.select_related('project'),
        id=proposal_id
    )
    project = proposal.project

    if project.client != request.user:
        messages.error(request, 'شما اجازه این کار را ندارید.')
        return redirect('projects_app:projects_list')

    if proposal.status != 'pending':
        messages.warning(request, 'فقط پیشنهادهای در انتظار قابل رد کردن هستند.')
        return redirect('projects_app:project_proposals', project_id=project.id)

    proposal.status = 'rejected'
    proposal.responded_at = timezone.now()
    proposal.reject_reason = request.POST.get('reason', '')
    proposal.save()

    create_notification(
        recipient=proposal.freelancer,
        sender=request.user,
        notif_type='proposal_rejected',
        title='پیشنهاد شما رد شد',
        message=f'پیشنهاد شما برای پروژه «{project.title}» رد شد.' +
                (f' دلیل: {proposal.reject_reason}' if proposal.reject_reason else ''),
        link=reverse('projects_app:project_detail', args=[project.id]),
    )

    messages.info(request, 'پیشنهاد رد شد.')
    return redirect('projects_app:project_proposals', project_id=project.id)

@login_required
def change_project_status(request, project_id, new_status):
    project = get_object_or_404(Project, id=project_id)

    is_client = (project.client == request.user)
    is_freelancer = (project.freelancer == request.user)

    if not (is_client or is_freelancer):
        messages.error(request, 'شما به این پروژه دسترسی ندارید')
        return redirect('projects_app:projects_list')

    if new_status not in dict(Project.PROJECT_STATUS_CHOICES):
        messages.error(request, 'وضعیت نامعتبر است.')
        return redirect('projects_app:project_detail', pk=project.id)

    if not project.can_transition_to(new_status):
        messages.error(request, f'تغییر وضعیت از «{project.get_status_display()}» به این حالت مجاز نیست.')
        return redirect('projects_app:project_detail', pk=project.id)

    if is_freelancer and not is_client:
        if not (project.status == 'in_progress' and new_status == 'completed'):
            messages.error(request, 'شما فقط می‌توانید پروژه را «تکمیل شده» کنید.')
            return redirect('projects_app:project_detail', pk=project.id)

    if new_status == 'in_progress' and not project.freelancer:
        messages.error(request, 'برای شروع پروژه باید ابتدا فریلنسر انتخاب شود.')
        return redirect('projects_app:project_proposals', project_id=project.id)

    old_status = project.get_status_display()
    project.status = new_status

    if new_status == 'cancelled':
        project.freelancer = None

    project.save()

    if is_client and project.freelancer:
        create_notification(
            recipient=project.freelancer,
            sender=request.user,
            notif_type='project_status_changed',
            title='وضعیت پروژه تغییر کرد',
            message=f'وضعیت پروژه «{project.title}» از «{old_status}» به «{new_status}» تغییر یافت.',
            link=reverse('projects_app:project_detail', args=[project.id]),
        )
    elif is_freelancer and not is_client:
        create_notification(
            recipient=project.client,
            sender=request.user,
            notif_type='project_status_changed',
            title='پروژه تکمیل شد ✅',
            message=f'فریلنسر پروژه «{project.title}» را تکمیل کرد.',
            link=reverse('projects_app:project_detail', args=[project.id]),
        )

    messages.success(request, f"وضعیت پروژه از {old_status} به {project.get_status_display()} تغییر یافت")
    return redirect('projects_app:project_detail', pk=project.id)

def user_can_create_project(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    try:
        return user.profile.is_client
    except Profile.DoesNotExist:
        return False
    
@login_required
def create_project(request):
    if not user_can_create_project(request.user):
        messages.error(request, 'فقط کارفرماها می‌توانند پروژه ایجاد کنند.')
        return redirect('projects_app:projects_list')

    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.client = request.user
            project.proposals_count = 0
            project.save()

            if project.status == 'published':
                messages.success(
                    request,
                    '✅ پروژه منتشر شد و فریلنسرها می‌توانند آن را ببینند.'
                )
            elif project.status == 'draft':
                messages.info(
                    request,
                    '📝 پروژه به عنوان پیش‌نویس ذخیره شد. هر وقت آماده بودی منتشرش کن.'
                )
            elif project.status == 'cancelled':
                messages.warning(request, 'پروژه ایجاد شد ولی در وضعیت لغو شده است.')

            return redirect('projects_app:project_detail', pk=project.id)
    else:
        form = ProjectForm()

    return render(request, 'projects_app/create_project.html', {'form': form})

@login_required
def request_settlement(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.freelancer != request.user:
        messages.error(request, 'فقط فریلنسر پروژه می‌تواند درخواست تسویه ثبت کند.')
        return redirect('projects_app:project_detail', pk=project.id)

    if project.status != 'in_progress':
        messages.error(request, 'درخواست تسویه فقط برای پروژه‌های در حال انجام ممکن است.')
        return redirect('projects_app:project_detail', pk=project.id)

    if hasattr(project, 'settlement'):
        messages.info(request, 'قبلاً درخواست تسویه ثبت شده است.')
        return redirect('projects_app:project_detail', pk=project.id)

    if request.method == 'POST':
        form = SettlementForm(request.POST)
        if form.is_valid():
            settlement = form.save(commit=False)
            settlement.project = project
            settlement.freelancer = request.user
            settlement.save()

            create_notification(
                recipient=project.client,
                sender=request.user,
                notif_type='settlement_requested',
                title='درخواست تسویه‌حساب',
                message=f'فریلنسر پروژه «{project.title}» درخواست تسویه ثبت کرد. لطفاً بررسی کنید.',
                link=reverse('projects_app:project_detail', args=[project.id]),
            )

            messages.success(request, 'درخواست تسویه ثبت شد و برای کارفرما ارسال گردید.')
            return redirect('projects_app:project_detail', pk=project.id)
    else:
        form = SettlementForm(initial={
            'amount': project.max_price or project.min_price,
        })

    return render(request, 'projects_app/settlement_form.html', {
        'form': form,
        'project': project,
    })


@login_required
def approve_settlement(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.client != request.user:
        messages.error(request, 'فقط کارفرما می‌تواند تسویه را تأیید کند.')
        return redirect('projects_app:project_detail', pk=project.id)

    settlement = getattr(project, 'settlement', None)
    if not settlement:
        messages.error(request, 'درخواست تسویه‌ای وجود ندارد.')
        return redirect('projects_app:project_detail', pk=project.id)

    if settlement.status != 'pending':
        messages.warning(request, 'این تسویه قبلاً بررسی شده است.')
        return redirect('projects_app:project_detail', pk=project.id)

    settlement.status = 'approved'
    settlement.approved_at = timezone.now()
    settlement.save()

    project.status = 'completed'
    project.save()

    create_notification(
        recipient=settlement.freelancer,
        sender=request.user,
        notif_type='settlement_approved',
        title='تسویه تأیید شد ✅',
        message=f'کارفرما تسویه پروژه «{project.title}» را تأیید کرد. مبلغ {settlement.net_amount:,} تومان به شما تعلق می‌گیرد.',
        link=reverse('projects_app:project_detail', args=[project.id]),
    )

    messages.success(request, 'تسویه تأیید و پروژه تکمیل شد.')
    return redirect('projects_app:project_detail', pk=project.id)


@login_required
def reject_settlement(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.client != request.user:
        messages.error(request, 'دسترسی ندارید.')
        return redirect('projects_app:project_detail', pk=project.id)

    settlement = getattr(project, 'settlement', None)
    if not settlement or settlement.status != 'pending':
        messages.warning(request, 'امکان رد کردن وجود ندارد.')
        return redirect('projects_app:project_detail', pk=project.id)

    reason = request.POST.get('reason', '').strip()
    settlement.status = 'rejected'
    settlement.note = reason
    settlement.save()

    create_notification(
        recipient=settlement.freelancer,
        sender=request.user,
        notif_type='settlement_rejected',
        title='تسویه رد شد',
        message=f'کارفرما تسویه پروژه «{project.title}» را رد کرد.' + (f' دلیل: {reason}' if reason else ''),
        link=reverse('projects_app:project_detail', args=[project.id]),
    )

    messages.info(request, 'تسویه رد شد.')
    return redirect('projects_app:project_detail', pk=project.id)

def dev_seed(request):
    if not settings.DEBUG:
        return HttpResponseForbidden('فقط در حالت توسعه')

    from projects_app.models import Project, Category, Settlement
    from accounts_app.models import Role

    client_role = Role.objects.filter(role_type='client').first()
    freelancer_role = Role.objects.filter(role_type='freelancer').first()

    if not client_role or not freelancer_role:
        return HttpResponseForbidden(
            'نقش‌های client و freelancer در دیتابیس نیست. اول از ادمین بسازید.'
        )

    client, created = User.objects.get_or_create(
        username='client1', defaults={'email': 'c@test.com'}
    )
    if created:
        client.set_password('test1234')
        client.save()
    p, _ = Profile.objects.get_or_create(user=client)
    p.role = client_role
    p.save()

    freelancer, created = User.objects.get_or_create(
        username='free1', defaults={'email': 'f@test.com'}
    )
    if created:
        freelancer.set_password('test1234')
        freelancer.save()
    p, _ = Profile.objects.get_or_create(user=freelancer)
    p.role = freelancer_role
    p.save()

    cat, _ = Category.objects.get_or_create(name='طراحی سایت')

    Project.objects.filter(
        title='طراحی سایت فروشگاهی', client=client
    ).delete()

    project = Project.objects.create(
        title='طراحی سایت فروشگاهی',
        description='یک سایت فروشگاهی با درگاه پرداخت',
        category=cat,
        status='in_progress',
        min_price=3_000_000,
        max_price=5_000_000,
        deadline=14,
        client=client,
        freelancer=freelancer,
    )

    return render(request, 'projects_app/dev_seed.html', {
        'client_username': 'client1',
        'client_password': 'test1234',
        'freelancer_username': 'free1',
        'freelancer_password': 'test1234',
        'project': project,
    })