from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=13, unique=True)
    genre = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    total_copies = models.IntegerField(default=1)
    available_copies = models.IntegerField(default=1)
    cover_image = models.ImageField(upload_to='book_covers/', null=True, blank=True)

    def __str__(self):
        return self.title

    @property
    def low_stock(self):
        return 0 < self.available_copies <= 2

    @property
    def low_stock_message(self):
        if self.low_stock:
            if self.available_copies == 1:
                return 'Only 1 copy left'
            return f'Only {self.available_copies} copies left'
        return ''


class Member(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='member_profile', null=True, blank=True)
    name = models.CharField(max_length=200)
    email = models.EmailField(max_length=254, unique=True)
    membership_number = models.CharField(max_length=20, unique=True)
    date_joined = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.membership_number:
            self.membership_number = self._generate_membership_number()
        super().save(*args, **kwargs)

    def _generate_membership_number(self):
        prefix = 'M'
        year = timezone.now().year
        base = f'{prefix}{year}'
        latest = Member.objects.filter(membership_number__startswith=base).order_by('-membership_number').first()
        if latest and latest.membership_number.startswith(base):
            suffix = latest.membership_number.replace(base, '')
            try:
                last_number = int(suffix)
            except ValueError:
                last_number = 0
        else:
            last_number = 0

        next_number = last_number + 1
        membership_number = f'{base}{next_number:04d}'
        while Member.objects.filter(membership_number=membership_number).exists():
            next_number += 1
            membership_number = f'{base}{next_number:04d}'
        return membership_number

    def __str__(self):
        return self.name


class BorrowRecord(models.Model):
    # 'related_name="borrows"' tells Django to use the keyword 'borrows' for trends queries
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrows')
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='borrows')
    borrow_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.member.name} borrowed {self.book.title}"

    @property
    def overdue_days(self):
        due_date = self.due_date
        if isinstance(due_date, str):
            due_date = timezone.datetime.strptime(due_date, '%Y-%m-%d').date()

        comparison_date = self.return_date or timezone.now().date()
        if isinstance(comparison_date, str):
            comparison_date = timezone.datetime.strptime(comparison_date, '%Y-%m-%d').date()

        if comparison_date <= due_date:
            return 0
        return (comparison_date - due_date).days

    @property
    def late_fee(self):
        days = self.overdue_days
        if days <= 0:
            return 0
        return ((days + 1) // 2) * 100

    @property
    def is_overdue(self):
        due_date = self.due_date
        if isinstance(due_date, str):
            due_date = timezone.datetime.strptime(due_date, '%Y-%m-%d').date()

        if not self.return_date and timezone.now().date() > due_date:
            return True
        return False
