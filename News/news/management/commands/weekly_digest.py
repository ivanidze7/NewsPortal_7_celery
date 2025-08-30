from django.core.management.base import BaseCommand
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from news.models import Post, Subscription
from datetime import timedelta


class Command(BaseCommand):
    help = 'Send weekly digest to subscribers'

    def handle(self, *args, **options):
        week_ago = timezone.now() - timedelta(days=7)

        # Для каждой категории и каждого подписчика
        for subscription in Subscription.objects.all():
            new_posts = Post.objects.filter(
                categories=subscription.category,
                created_at__gte=week_ago
            )

            if new_posts.exists():
                self.send_digest(subscription.user, new_posts, subscription.category)

    def send_digest(self, user, posts, category):
        subject = f'Еженедельная подборка статей в категории "{category.name}"'
        html_content = render_to_string('email/weekly_digest.html', {
            'user': user,
            'posts': posts,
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