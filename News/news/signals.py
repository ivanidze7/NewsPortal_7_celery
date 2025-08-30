from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from .models import Post, Subscription
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Post
from .tasks import send_new_post_notification





User = get_user_model()



@receiver(post_save, sender=User)
def assign_user_to_group(sender, instance, created, **kwargs):
    if created:
        common_group = Group.objects.get_or_create(name='common')[0]
        instance.groups.add(common_group)


@receiver(post_save, sender=Post)
def notify_subscribers(sender, instance, created, **kwargs):
    if created:
        for category in instance.categories.all():
            subscriptions = Subscription.objects.filter(category=category)
            for subscription in subscriptions:
                send_new_post_email(subscription.user, instance, category)


def send_new_post_email(user, post, category):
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


@receiver(post_save, sender=User)
def send_welcome_email(sender, instance, created, **kwargs):
    if created and instance.email:
        subject = 'Добро пожаловать в News Portal!'
        html_content = render_to_string('email/welcome.html', {
            'user': instance,
            'SITE_URL': settings.SITE_URL
        })

        msg = EmailMultiAlternatives(
            subject=subject,
            body='Добро пожаловать в наше приложение!',
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[instance.email],
        )
        msg.attach_alternative(html_content, "text/html")
        (msg.send()

@receiver(post_save, sender=Post))
def notify_subscribers(sender, instance, created, **kwargs):
    if created:
        # Отправляем задачу в Celery вместо синхронной отправки
        send_new_post_notification.delay(instance.id)