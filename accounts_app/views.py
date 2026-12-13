from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from .forms import UserLoginForm, UserRegisterForm, PasswordResetForm, UserForm, ProfileForm, PortfolioItemForm, EducationForm, WorkExperienceForm, SocialLinkForm, ReviewForm
from django.contrib import messages
from .models import Profile, Skill, PortfolioItem, Education, WorkExperience, SocialLink, Review
from chat_app.models import ChatRoom
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q

def user_login(request):
    if request.user.is_authenticated:
        return redirect('home_app:home_view')

    if request.method == 'POST':
        form = UserLoginForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')

            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, 'با موفقیت وارد سیستم شدید')
                return redirect('home_app:home_view')
            else:
                messages.error(request, 'نام کاربری یا رمز عبور اشتباه است')

        else:
            messages.error(request, 'لطفا اطلاعات را به درستی وارد کنید')

    else:
        form = UserLoginForm()

    return render(request, "accounts_app/login.html", {'form': form})

def user_register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data.get('username')
            email = form.cleaned_data.get('email')
            full_name = form.cleaned_data.get('full_name')
            password1 = form.cleaned_data.get('password1')
            password2 = form.cleaned_data.get('password2')
            
            if password1 != password2:
                messages.error(request, 'رمز عبور و تکرار آن مطابقت ندارند')
                return render(request, "accounts_app/register.html", {'form': form})
            
            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password1
                )
                if full_name:
                    name_parts = full_name.split(' ', 1)
                    user.first_name = name_parts[0]
                    if len(name_parts) > 1:
                        user.last_name = name_parts[1]
                    user.save()
                
                messages.success(request, 'ثبت نام با موفقیت انجام شد')

                if request.user.is_authenticated:
                    logout(request)
                    messages.error(request, 'با موفقیت از سیستم خارج شدید')
                    return redirect("accounts_app:user_login")
                else:
                    login(request, user)
                    messages.success(request, 'با موفقیت وارد سیستم شدید')
                
            except Exception as e:
                messages.error(request, f'خطا در ایجاد کاربر: {e}')
                return render(request, "accounts_app/register.html", {'form': form})
        
        else:
            messages.error(request, 'لطفا اطلاعات را به درستی وارد کنید')

    else:
        form = UserRegisterForm()

    return render(request, "accounts_app/register.html", {'form': form})

@login_required
def user_logout(request):
    logout(request)
    messages.error(request, 'با موفقیت از سیستم خارج شدید')
    return redirect('accounts_app:user_login')

def user_reset_password(request, user_id=None):
    if user_id is None:
        if request.user.is_authenticated:
            user = request.user
        else:
            messages.error(request, 'برای تغییر رمز عبور باید وارد سیستم شوید')
            return redirect('accounts_app:user_login')
    else:
        user = get_object_or_404(User, id=user_id)
        
        if request.user.is_authenticated and request.user.id != user_id:
            messages.error(request, 'شما مجاز به تغییر رمز عبور این کاربر نیستید')
            return redirect('accounts_app:user_login')

    if request.method == 'POST':
        form = PasswordResetForm(request.POST)

        if form.is_valid():
            new_password = form.cleaned_data.get('password')

            user.set_password(new_password)
            user.save()

            if request.user.is_authenticated:
                update_session_auth_hash(request, user)

            messages.success(request, 'رمز عبور با موفقیت تغییر یافت')

            logout(request)
            messages.info(request, 'لطفا دوباره وارد سیستم شوید')
            return redirect('accounts_app:user_login')
        else:
            messages.error(request, 'لطفا اطلاعات را به درستی وارد کنید')
    else:
        form = PasswordResetForm()

    return render(request, 'accounts_app/reset_password.html', {'form': form})

@login_required
def user_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('accounts_app:user_login')

    profile = get_object_or_404(Profile, user=request.user)

    context = {
        'profile': profile,
        'user': request.user,
        'skills': profile.skills.all(),
    }
    
    return render(request, "accounts_app/dashboard.html", context)

@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile,
        )

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, '✅ پروفایل با موفقیت به‌روزرسانی شد.')
            return redirect('accounts_app:user_dashboard')
        else:
            messages.error(request, '⚠️ لطفاً خطاهای فرم را برطرف کنید.')
    else:
        user_form = UserForm(instance=request.user)
        profile_form = ProfileForm(instance=profile)

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'accounts_app/edit_profile.html', context)

@login_required
def portfolio_list(request):
    items = PortfolioItem.objects.filter(user=request.user)

    context = {
        'items': items,
        'items_count': items.count(),
        'featured_count': items.filter(is_featured=True).count(),
    }

    return render(request, 'accounts_app/portfolio_list.html', context)

@login_required
def portfolio_add(request):
    if request.method == 'POST':
        form = PortfolioItemForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            item = form.save()
            messages.success(request, f'✅ «{item.title}» با موفقیت اضافه شد.')
            return redirect('accounts_app:portfolio_list')
        else:
            messages.error(request, '⚠️ لطفاً خطاهای فرم را برطرف کنید.')
    else:
        form = PortfolioItemForm()

    return render(request, 'accounts_app/portfolio_form.html', {
        'form': form,
        'is_edit': False,
    })

@login_required
def portfolio_edit(request, item_id):
    item = get_object_or_404(PortfolioItem, id=item_id, user=request.user)

    if request.method == 'POST':
        form = PortfolioItemForm(request.POST, request.FILES, instance=item, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '✅ تغییرات ذخیره شد.')
            return redirect('accounts_app:portfolio_list')
        else:
            messages.error(request, '⚠️ لطفاً خطاهای فرم را برطرف کنید.')
    else:
        form = PortfolioItemForm(instance=item)

    return render(request, 'accounts_app/portfolio_form.html', {
        'form': form,
        'item': item,
        'is_edit': True,
    })

@login_required
@require_POST
def portfolio_delete(request, item_id):
    item = get_object_or_404(PortfolioItem, id=item_id, user=request.user)

    if item.file:
        item.file.delete(save=False)
    if item.thumbnail:
        item.thumbnail.delete(save=False)

    title = item.title
    item.delete()
    messages.success(request, f'«{title}» حذف شد.')
    return redirect('accounts_app:portfolio_list')

@login_required
@require_POST
def portfolio_toggle_featured(request, item_id):
    item = get_object_or_404(PortfolioItem, id=item_id, user=request.user)
    item.is_featured = not item.is_featured
    item.save(update_fields=['is_featured'])
    return JsonResponse({
        'ok': True,
        'is_featured': item.is_featured,
    })

def public_portfolio(request, username):
    user_obj = get_object_or_404(User, username=username)

    items = PortfolioItem.objects.filter(
        user=user_obj,
        is_public=True,
    ).order_by('-is_featured', 'order', '-created_at')

    type_filter = request.GET.get('type')
    if type_filter in ['image', 'video', 'link']:
        items = items.filter(item_type=type_filter)

    is_own = (request.user.is_authenticated and request.user == user_obj)

    context = {
        'portfolio_user': user_obj,
        'items': items,
        'is_own': is_own,
        'current_filter': type_filter or 'all',
        'total_count': items.count(),
    }
    return render(request, 'accounts_app/portfolio_public.html', context)

@login_required
def resume_edit(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    educations = Education.objects.filter(user=request.user)
    works = WorkExperience.objects.filter(user=request.user)
    links = SocialLink.objects.filter(user=request.user)

    context = {
        'profile': profile,
        'educations': educations,
        'works': works,
        'links': links,
    }
    return render(request, 'accounts_app/resume_edit.html', context)

@login_required
def education_add(request):
    if request.method == 'POST':
        form = EducationForm(request.POST)
        if form.is_valid():
            edu = form.save(commit=False)
            edu.user = request.user
            edu.save()
            messages.success(request, 'تحصیلات اضافه شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = EducationForm()
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'افزودن تحصیلات',
    })


@login_required
def education_edit(request, edu_id):
    edu = get_object_or_404(Education, id=edu_id, user=request.user)
    if request.method == 'POST':
        form = EducationForm(request.POST, instance=edu)
        if form.is_valid():
            form.save()
            messages.success(request, 'تحصیلات ویرایش شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = EducationForm(instance=edu)
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'ویرایش تحصیلات',
    })


@login_required
@require_POST
def education_delete(request, edu_id):
    edu = get_object_or_404(Education, id=edu_id, user=request.user)
    edu.delete()
    messages.success(request, 'تحصیلات حذف شد.')
    return redirect('accounts_app:resume_edit')

@login_required
def work_add(request):
    if request.method == 'POST':
        form = WorkExperienceForm(request.POST)
        if form.is_valid():
            work = form.save(commit=False)
            work.user = request.user
            work.save()
            messages.success(request, 'سابقه کاری اضافه شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = WorkExperienceForm()
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'افزودن سابقه کاری',
    })


@login_required
def work_edit(request, work_id):
    work = get_object_or_404(WorkExperience, id=work_id, user=request.user)
    if request.method == 'POST':
        form = WorkExperienceForm(request.POST, instance=work)
        if form.is_valid():
            form.save()
            messages.success(request, 'سابقه کاری ویرایش شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = WorkExperienceForm(instance=work)
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'ویرایش سابقه کاری',
    })


@login_required
@require_POST
def work_delete(request, work_id):
    work = get_object_or_404(WorkExperience, id=work_id, user=request.user)
    work.delete()
    messages.success(request, 'سابقه کاری حذف شد.')
    return redirect('accounts_app:resume_edit')

@login_required
def link_add(request):
    if request.method == 'POST':
        form = SocialLinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.user = request.user
            link.save()
            messages.success(request, 'لینک اضافه شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = SocialLinkForm()
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'افزودن لینک',
    })


@login_required
def link_edit(request, link_id):
    link = get_object_or_404(SocialLink, id=link_id, user=request.user)
    if request.method == 'POST':
        form = SocialLinkForm(request.POST, instance=link)
        if form.is_valid():
            form.save()
            messages.success(request, 'لینک ویرایش شد.')
            return redirect('accounts_app:resume_edit')
    else:
        form = SocialLinkForm(instance=link)
    return render(request, 'accounts_app/resume_form.html', {
        'form': form, 'title': 'ویرایش لینک',
    })


@login_required
@require_POST
def link_delete(request, link_id):
    link = get_object_or_404(SocialLink, id=link_id, user=request.user)
    link.delete()
    messages.success(request, 'لینک حذف شد.')
    return redirect('accounts_app:resume_edit')

def public_resume(request, username):
    user_obj = get_object_or_404(User, username=username)
    profile, _ = Profile.objects.get_or_create(user=user_obj)

    context = {
        'resume_user': user_obj,
        'profile': profile,
        'educations': Education.objects.filter(user=user_obj),
        'works': WorkExperience.objects.filter(user=user_obj),
        'links': SocialLink.objects.filter(user=user_obj),
        'portfolio_items': PortfolioItem.objects.filter(user=user_obj, is_public=True)[:6],
        'is_own': request.user.is_authenticated and request.user == user_obj,
    }
    return render(request, 'accounts_app/resume_public.html', context)

def freelancers_list(request):
    profiles = Profile.objects.select_related('user', 'role').prefetch_related('skills')

    profiles = profiles.filter(
        Q(role__role_type='freelancer') | Q(role__role_type='both')
    )

    search = request.GET.get('search', '').strip()
    if search:
        profiles = profiles.filter(
            Q(user__username__icontains=search) |
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(bio__icontains=search) |
            Q(skills__name__icontains=search)
        ).distinct()

    skill_ids = request.GET.getlist('skill')
    if skill_ids:
        profiles = profiles.filter(skills__id__in=skill_ids).distinct()

    min_rating = request.GET.get('min_rating', '')
    if min_rating:
        try:
            profiles = profiles.filter(rating__gte=float(min_rating))
        except (ValueError, TypeError):
            pass

    if request.GET.get('verified') == 'true':
        profiles = profiles.filter(is_identity_verified=True)

    sort = request.GET.get('sort', '-rating')
    valid_sorts = {
        '-rating': 'بیشترین امتیاز',
        'rating': 'کمترین امتیاز',
        '-total_projects': 'بیشترین پروژه',
        'total_projects': 'کمترین پروژه',
        '-created_at': 'جدیدترین',
        'created_at': 'قدیمی‌ترین',
    }
    if sort not in valid_sorts:
        sort = '-rating'
    profiles = profiles.order_by(sort)

    paginator = Paginator(profiles, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    from .models import Skill
    all_skills = Skill.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'profiles': page_obj,
        'all_skills': all_skills,
        'search_query': search,
        'selected_skills': skill_ids,
        'min_rating': min_rating,
        'verified_filter': request.GET.get('verified', ''),
        'selected_sort': sort,
        'total_count': paginator.count,
    }
    return render(request, 'accounts_app/freelancers_list.html', context)

def freelancer_profile(request, username):
    user_obj = get_object_or_404(User, username=username)
    profile, _ = Profile.objects.get_or_create(user=user_obj)

    from projects_app.models import Project, Proposal
    stats = {
        'completed_projects': Project.objects.filter(
            freelancer=user_obj, status='completed'
        ).count(),
        'in_progress': Project.objects.filter(
            freelancer=user_obj, status='in_progress'
        ).count(),
        'proposals_count': Proposal.objects.filter(freelancer=user_obj).count(),
        'accepted_count': Proposal.objects.filter(
            freelancer=user_obj, status='accepted'
        ).count(),
    }

    educations = Education.objects.filter(user=user_obj)
    works = WorkExperience.objects.filter(user=user_obj)
    links = SocialLink.objects.filter(user=user_obj)

    portfolio_items = PortfolioItem.objects.filter(
        user=user_obj, is_public=True
    ).order_by('-is_featured', '-created_at')[:6]

    is_own = request.user.is_authenticated and request.user == user_obj

    from .models import Invitation
    already_invited = False
    if request.user.is_authenticated and not is_own:
        already_invited = Invitation.objects.filter(
            from_user=request.user, to_user=user_obj
        ).exists()

    context = {
        'profile_user': user_obj,
        'profile': profile,
        'stats': stats,
        'educations': educations,
        'works': works,
        'links': links,
        'portfolio_items': portfolio_items,
        'is_own': is_own,
        'already_invited': already_invited,
    }
    return render(request, 'accounts_app/freelancer_profile.html', context)

@login_required
def invite_freelancer(request, username):
    try:
        my_profile = request.user.profile
        if my_profile.role.role_type not in ('client', 'both') and not request.user.is_superuser:
            messages.error(request, 'فقط کارفرماها می‌توانند دعوت به همکاری ارسال کنند.')
            return redirect('accounts_app:freelancer_profile', username=username)
    except Exception:
        messages.error(request, 'شما دسترسی ندارید.')
        return redirect('accounts_app:freelancers_list')

    user_obj = get_object_or_404(User, username=username)

    if user_obj == request.user:
        messages.error(request, 'نمی‌توانید خودتان را دعوت کنید.')
        return redirect('accounts_app:freelancer_profile', username=username)

    from .models import Invitation
    if Invitation.objects.filter(from_user=request.user, to_user=user_obj).exists():
        messages.warning(request, 'شما قبلاً برای این فریلنسر دعوت فرستاده‌اید.')
        return redirect('accounts_app:freelancer_profile', username=username)

    from projects_app.models import Project
    my_projects = Project.objects.filter(
        client=request.user, status='published'
    ).order_by('-created_at')

    if request.method == 'POST':
        project_id = request.POST.get('project_id')
        message_text = request.POST.get('message', '').strip()

        project = None
        if project_id:
            project = get_object_or_404(Project, id=project_id, client=request.user)

        if not message_text:
            messages.error(request, 'لطفاً متن دعوت‌نامه را وارد کنید.')
        else:
            invitation = Invitation.objects.create(
                from_user=request.user,
                to_user=user_obj,
                project=project,
                message=message_text,
            )

            from notifications_app.models import create_notification
            from django.urls import reverse
            create_notification(
                recipient=user_obj,
                sender=request.user,
                notif_type='project_status_changed',
                title='دعوت به همکاری',
                message=f'{request.user.username} شما را به همکاری دعوت کرد.',
                link=reverse('accounts_app:my_invitations'),
            )

            messages.success(request, f'دعوت‌نامه برای {user_obj.username} ارسال شد.')
            return redirect('accounts_app:freelancer_profile', username=username)

    return render(request, 'accounts_app/invite_freelancer.html', {
        'profile_user': user_obj,
        'my_projects': my_projects,
    })

@login_required
def my_invitations(request):
    from .models import Invitation
    invitations = Invitation.objects.filter(
        to_user=request.user
    ).select_related('from_user', 'project').order_by('-created_at')

    invitations.filter(is_read=False).update(is_read=True)

    return render(request, 'accounts_app/my_invitations.html', {
        'invitations': invitations,
    })

@login_required
def submit_review(request, project_id):
    from projects_app.models import Project

    project = get_object_or_404(Project, id=project_id)

    if project.client != request.user:
        messages.error(request, 'فقط کارفرمای پروژه می‌تواند نظر بدهد.')
        return redirect('projects_app:project_detail', pk=project.id)

    if project.status != 'completed':
        messages.warning(request, 'فقط بعد از تکمیل پروژه می‌توانید نظر بدهید.')
        return redirect('projects_app:project_detail', pk=project.id)

    if not project.freelancer:
        messages.error(request, 'این پروژه فریلنسر ندارد.')
        return redirect('projects_app:project_detail', pk=project.id)

    if Review.objects.filter(project=project, reviewer=request.user).exists():
        messages.warning(request, 'شما قبلاً برای این پروژه نظر داده‌اید.')
        return redirect('projects_app:project_detail', pk=project.id)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.project = project
            review.reviewer = request.user
            review.freelancer = project.freelancer
            review.save()

            update_freelancer_rating(project.freelancer)

            from notifications_app.models import create_notification
            from django.urls import reverse
            create_notification(
                recipient=project.freelancer,
                sender=request.user,
                notif_type='project_status_changed',
                title='نظر جدید دریافت کردید',
                message=f'{request.user.username} برای پروژه «{project.title}» به شما امتیاز داد.',
                link=reverse('accounts_app:freelancer_profile', args=[project.freelancer.username]),
            )

            messages.success(request, '✅ نظر شما ثبت شد. ممنون از بازخوردتون!')
            return redirect('projects_app:project_detail', pk=project.id)
    else:
        form = ReviewForm()

    return render(request, 'accounts_app/submit_review.html', {
        'form': form,
        'project': project,
    })

@login_required
def edit_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            update_freelancer_rating(review.freelancer)
            messages.success(request, '✅ نظر شما ویرایش شد.')
            return redirect('projects_app:project_detail', pk=review.project.id)
    else:
        form = ReviewForm(instance=review)

    return render(request, 'accounts_app/submit_review.html', {
        'form': form,
        'project': review.project,
        'is_edit': True,
        'review': review,
    })

@login_required
@require_POST
def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)
    freelancer = review.freelancer
    project_id = review.project.id
    review.delete()
    update_freelancer_rating(freelancer)
    messages.success(request, 'نظر حذف شد.')
    return redirect('projects_app:project_detail', pk=project_id)

def update_freelancer_rating(user):
    from django.db.models import Avg
    result = Review.objects.filter(
        freelancer=user, is_public=True
    ).aggregate(avg=Avg('rating'))

    avg = result['avg'] or 0
    try:
        profile = user.profile
        profile.rating = round(avg, 1)
        profile.save(update_fields=['rating'])
    except Exception:
        pass

def freelancer_reviews(request, username):
    from django.contrib.auth.models import User
    user_obj = get_object_or_404(User, username=username)

    reviews = Review.objects.filter(
        freelancer=user_obj, is_public=True
    ).select_related('reviewer', 'project').order_by('-created_at')

    rating_filter = request.GET.get('rating')
    if rating_filter in ['1', '2', '3', '4', '5']:
        reviews = reviews.filter(rating=int(rating_filter))

    stats = reviews.aggregate(
        avg=Avg('rating'),
        total=Count('id'),
    )

    distribution = {}
    for star in [5, 4, 3, 2, 1]:
        distribution[star] = reviews.filter(rating=star).count()

    from django.core.paginator import Paginator
    paginator = Paginator(reviews, 10)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'accounts_app/freelancer_reviews.html', {
        'profile_user': user_obj,
        'page_obj': page_obj,
        'reviews': page_obj,
        'avg_rating': round(stats['avg'] or 0, 1),
        'total_reviews': stats['total'],
        'distribution': distribution,
        'rating_filter': rating_filter,
    })
