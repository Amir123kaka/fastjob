from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import ChatRoom, Message
from .forms import MessageForm
import mimetypes
from django.utils.text import get_valid_filename



@login_required
def chat_list(request):
    rooms = ChatRoom.objects.filter(
        Q(client=request.user) | Q(freelancer=request.user)
    ).select_related('project', 'client', 'freelancer')

    room_data = []
    for room in rooms:
        last = room.last_message()
        room_data.append({
            'room': room,
            'other': room.other_user(request.user),
            'last_message': last,
            'unread': room.unread_count_for(request.user),
        })

    return render(request, 'chat_app/chat_list.html', {
        'room_data': room_data,
    })


@login_required
def chat_room(request, room_id):
    room = get_object_or_404(
        ChatRoom.objects.select_related('project', 'client', 'freelancer'),
        id=room_id
    )

    if not room.has_access(request.user):
        messages.error(request, 'شما به این چت دسترسی ندارید.')
        return redirect('chat_app:chat_list')

    room.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    msgs = room.messages.select_related('sender').order_by('created_at')
    other = room.other_user(request.user)

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.room = room
            msg.sender = request.user
            msg.save()
            return redirect('chat_app:chat_room', room_id=room.id)
    else:
        form = MessageForm()

    return render(request, 'chat_app/chat_room.html', {
        'room': room,
        'messages_list': msgs,
        'other': other,
        'form': form,
    })


def _detect_attachment_type(uploaded_file):
    """نوع پیوست را از MIME تشخیص می‌دهد."""
    mime, _ = mimetypes.guess_type(uploaded_file.name)
    if mime:
        if mime.startswith('image/'):
            return 'image'
        if mime.startswith('video/'):
            return 'video'
    return 'file'


@login_required
@require_POST
def send_message(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)

    if not room.has_access(request.user):
        return JsonResponse({'ok': False, 'error': 'دسترسی ندارید'}, status=403)

    text = request.POST.get('text', '').strip()[:2000]
    attachment = request.FILES.get('attachment')

    if not text and not attachment:
        return JsonResponse({'ok': False, 'error': 'متن یا فایل لازمه'}, status=400)

    if attachment and attachment.size > 100 * 1024 * 1024:
        return JsonResponse({'ok': False, 'error': 'حجم فایل بیش از ۱۰۰ مگابایته'}, status=400)

    msg = Message(room=room, sender=request.user, text=text)

    if attachment:
        msg.attachment = attachment
        msg.attachment_name = get_valid_filename(attachment.name)
        msg.attachment_type = _detect_attachment_type(attachment)

    msg.save()
    room.save(update_fields=['updated_at'])

    return JsonResponse({
        'ok': True,
        'message': {
            'id': msg.id,
            'text': msg.text,
            'sender': msg.sender.username,
            'sender_id': msg.sender.id,
            'created_at': msg.created_at.strftime('%H:%M'),
            'is_mine': True,
            'attachment_url': msg.attachment.url if msg.attachment else None,
            'attachment_type': msg.attachment_type,
            'attachment_name': msg.attachment_name,
        }
    })


@login_required
def fetch_messages(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)

    if not room.has_access(request.user):
        return JsonResponse({'ok': False}, status=403)

    last_id = request.GET.get('last_id', 0)
    try:
        last_id = int(last_id)
    except (ValueError, TypeError):
        last_id = 0

    new_msgs = room.messages.filter(id__gt=last_id).select_related('sender')

    new_msgs.exclude(sender=request.user).update(is_read=True)

    data = [{
        'id': m.id,
        'text': m.text,
        'sender': m.sender.username,
        'sender_id': m.sender.id,
        'created_at': m.created_at.strftime('%H:%M'),
        'is_mine': m.sender_id == request.user.id,
        'attachment_url': m.attachment.url if m.attachment else None,
        'attachment_type': m.attachment_type,
        'attachment_name': m.attachment_name,
    } for m in new_msgs]

    return JsonResponse({'ok': True, 'messages': data})


@login_required
def unread_total(request):
    rooms = ChatRoom.objects.filter(
        Q(client=request.user) | Q(freelancer=request.user)
    )
    total = 0
    for room in rooms:
        total += room.unread_count_for(request.user)
    return JsonResponse({'count': total})

@login_required
def start_chat(request, username):
    from django.contrib.auth.models import User

    other = get_object_or_404(User, username=username)

    if other == request.user:
        messages.error(request, 'نمی‌توانید با خودتان چت کنید.')
        return redirect('chat_app:chat_list')

    room = ChatRoom.objects.filter(
        room_type='direct',
    ).filter(
        Q(client=request.user, freelancer=other) |
        Q(client=other, freelancer=request.user)
    ).first()

    if not room:
        room = ChatRoom.objects.create(
            room_type='direct',
            client=request.user,
            freelancer=other,
        )

    return redirect('chat_app:chat_room', room_id=room.id)
