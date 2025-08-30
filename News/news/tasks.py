from celery import shared_task
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import Post, Subscription


@shared_task
def send_new_post_notification(post_id):
    post = Post.objects.get(id=post_id)

    for category in post.categories.all():
        subscriptions = Subscription.objects.filter(category=category)
        for subscription in subscriptions:
            send_single_notification.delay(subscription.user.id, post.id, category.id)


@shared_task
def send_single_notification(user_id, post_id, category_id):
    from django.contrib.auth.models import User
    user = User.objects.get(id=user_id)
    post = Post.objects.get(id=post_id)
    category = Category.objects.get(id=category_id)

    subject = post.title
    html_content = render_to_string('email/new_post.html', {
        'post': post,
        'user': user,
        'category': category,
        'SITE_URL': settings.SITE_URL
    })

    msg = EmailMultiAlternatives(
        subject=subject,
        body=f'Здравствуй, {user.username}. Новая статья в твоём любимом разделе!',
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()


@shared_task
def send_weekly_digest():
    week_ago = timezone.now() - timedelta(days=7)

    for subscription in Subscription.objects.all():
        new_posts = Post.objects.filter(
            categories=subscription.category,
            created_at__gte=week_ago
        )

        if new_posts.exists():
            send_single_digest.delay(subscription.user.id, subscription.category.id)


@shared_task
def send_single_digest(user_id, category_id):
    from django.contrib.auth.models import User
    from datetime import timedelta

    user = User.objects.get(id=user_id)
    category = Category.objects.get(id=category_id)
    week_ago = timezone.now() - timedelta(days=7)

    new_posts = Post.objects.filter(
        categories=category,
        created_at__gte=week_ago
    )

    subject = f'Еженедельная подборка новостей в категории "{category.name}"'
    html_content = render_to_string('email/weekly_digest.html', {
        'user': user,
        'posts': new_posts,
        'category': category,
        'SITE_URL': settings.SITE_URL
    })

    msg = EmailMultiAlternatives(
        subject=subject,
        body='Еженедельная подборка новых статей',
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()