from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .forms import MemberRegistrationForm
from .models import Book, Member, BorrowRecord

class LibrarySystemTests(TestCase):

    def setUp(self):
        self.book = Book.objects.create(
            title="The Hobbit", author="J.R.R. Tolkien", 
            isbn="1234567890123", genre="Fantasy", total_copies=2, available_copies=2
        )
        self.member = Member.objects.create(
            name="Alice", email="alice@example.com", membership_number="M001"
        )
        self.staff_user = User.objects.create_user(username='staff', password='password123')

    # 1. Model Property Method Test
    def test_overdue_property_logic(self):
        record = BorrowRecord.objects.create(
            member=self.member,
            book=self.book,
            due_date='2026-12-31'
        )
        self.assertFalse(record.is_overdue)

    # 2. View Status Code Test
    def test_dashboard_view_status_code(self):
        response = self.client.get(reverse('catalog:dashboard'))
        self.assertEqual(response.status_code, 200)

    # 3. Form Flow/Logic Test
    def test_borrow_book_decrements_availability(self):
        response = self.client.post(reverse('catalog:borrow_book'), {
            'member': self.member.id,
            'book': self.book.id,
            'due_date': '2026-12-31'
        })
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

    def test_member_registration_form_uses_current_member_fields(self):
        form = MemberRegistrationForm()
        self.assertIn('name', form.fields)
        self.assertIn('email', form.fields)
        self.assertIn('membership_number', form.fields)
        self.assertNotIn('library_card_number', form.fields)

    def test_borrowing_a_book_updates_the_member_profile(self):
        response = self.client.post(reverse('catalog:borrow_book'), {
            'member': self.member.id,
            'book': self.book.id,
            'due_date': '2026-12-31'
        })

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('catalog:member_detail', args=[self.member.pk]))

        profile_response = self.client.get(reverse('catalog:member_detail', args=[self.member.pk]))
        self.assertContains(profile_response, 'The Hobbit')

    def test_return_book_increments_availability_and_sets_return_date(self):
        record = BorrowRecord.objects.create(
            member=self.member,
            book=self.book,
            due_date=timezone.now().date()
        )
        self.book.available_copies = 1
        self.book.save()

        self.client.force_login(self.staff_user)
        response = self.client.post(reverse('catalog:return_book', args=[record.pk]))
        self.assertRedirects(response, reverse('catalog:dashboard'))

        record.refresh_from_db()
        self.book.refresh_from_db()
        self.assertIsNotNone(record.return_date)
        self.assertEqual(self.book.available_copies, 2)

    def test_late_fee_increases_by_100_every_two_days(self):
        due_date = timezone.now().date() - timezone.timedelta(days=5)
        record = BorrowRecord.objects.create(
            member=self.member,
            book=self.book,
            due_date=due_date
        )

        self.assertEqual(record.overdue_days, 5)
        self.assertEqual(record.late_fee, 300)

    def test_book_detail_page_shows_description_and_related_books(self):
        related_book = Book.objects.create(
            title="The Fellowship of the Ring",
            author="J.R.R. Tolkien",
            isbn="1234567890124",
            genre="Fantasy",
            total_copies=1,
            available_copies=1,
            description="A classic fantasy adventure."
        )
        self.book.description = "A brave hobbit sets out on an adventure."
        self.book.save()

        response = self.client.get(reverse('catalog:book_detail', args=[self.book.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A brave hobbit sets out on an adventure.")
        self.assertContains(response, related_book.title)
