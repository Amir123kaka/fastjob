from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Notification

@login_required
def notifications_list(request):
    notifications = request.user.notifications.select_related('sender')

    status_filter = request.GET.get('status')
    if status_filter == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status_filter == 'read':
        notifications = notifications.filter(is_read=True)

    if request.GET.get('mark_all_read') == '1':
        request.user.notifications.filter(is_read=False).update(is_read=True)

    context = {
        'notifications': notifications,
        'unread_count': request.user.notifications.filter(is_read=False).count(),
        'all_count': request.user.notifications.count(),
        'current_filter': status_filter or 'all',
    }
    return render(request, 'notifications/notifications_list.html', context)

@login_required
def notification_open(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, recipient=request.user)
    notif.mark_as_read()
    if notif.link:
        return redirect(notif.link)
    return redirect('notifications_app:notifications_list')

@login_required
@require_POST
def mark_as_read(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, recipient=request.user)
    notif.mark_as_read()
    return JsonResponse({'ok': True})

@login_required
@require_POST
def mark_all_read(request):
    count = request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({'ok': True, 'updated': count})

@login_required
def unread_count(request):
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({'count': count})
