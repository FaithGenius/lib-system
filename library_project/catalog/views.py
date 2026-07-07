from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView, ListView, DetailView, CreateView, UpdateView, FormView
from django.urls import reverse_lazy
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin

from .forms import BorrowForm, MemberRegistrationForm
from .models import Book, Member, BorrowRecord


class DashboardView(TemplateView):
    template_name = 'catalog/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_books'] = Book.objects.count()
        context['total_members'] = Member.objects.count()
        context['overdue_borrows'] = BorrowRecord.objects.filter(
            return_date__isnull=True,
            due_date__lt=timezone.now().date()
        )
        return context


class BookListView(ListView):
    model = Book
    template_name = 'catalog/book_list.html'
    context_object_name = 'books'
    paginate_by = None

    def get_queryset(self):
        query = self.request.GET.get('q', '').strip()
        queryset = Book.objects.all().order_by('title')
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query))
        return queryset


class BookDetailView(DetailView):
    model = Book
    template_name = 'catalog/book_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book = self.object
        related_books = Book.objects.filter(
            Q(author__iexact=book.author) | Q(genre__iexact=book.genre)
        ).exclude(pk=book.pk).distinct()[:4]

        if not related_books:
            related_books = Book.objects.exclude(pk=book.pk).order_by('?')[:4]

        context['related_books'] = related_books
        return context


class BookCreateView(PermissionRequiredMixin, CreateView):
    model = Book
    fields = ['title', 'author', 'isbn', 'genre', 'description', 'total_copies', 'available_copies', 'cover_image']
    template_name = 'catalog/book_form.html'
    success_url = reverse_lazy('catalog:book_list')
    permission_required = 'catalog.add_book'

    def form_valid(self, form):
        response = super().form_valid(form)
        return redirect('catalog:book_list')


class BookUpdateView(PermissionRequiredMixin, UpdateView):
    model = Book
    fields = ['title', 'author', 'isbn', 'genre', 'description', 'total_copies', 'available_copies', 'cover_image']
    template_name = 'catalog/book_form.html'
    success_url = reverse_lazy('catalog:book_list')
    permission_required = 'catalog.change_book'

    def form_valid(self, form):
        response = super().form_valid(form)
        return redirect('catalog:book_list')


class MemberListView(ListView):
    model = Member
    template_name = 'catalog/member_list.html'
    context_object_name = 'members'


class MemberDetailView(DetailView):
    model = Member
    template_name = 'catalog/member_profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['my_borrows'] = BorrowRecord.objects.filter(member=self.object).order_by('-borrow_date')
        return context


class MemberCreateView(PermissionRequiredMixin, FormView):
    template_name = 'catalog/member_form.html'
    form_class = MemberRegistrationForm
    permission_required = 'catalog.add_member'

    def form_valid(self, form):
        member = form.save()
        return redirect('catalog:member_detail', pk=member.pk)


class BorrowBookView(CreateView):
    model = BorrowRecord
    form_class = BorrowForm
    template_name = 'catalog/borrow_form.html'
    success_url = reverse_lazy('catalog:book_list')

    def get_initial(self):
        initial = super().get_initial()
        book_id = self.request.GET.get('prefilled_book')
        if book_id:
            initial['book'] = book_id
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book_id = self.request.GET.get('prefilled_book')
        if book_id:
            context['prefilled_book'] = Book.objects.filter(pk=book_id).first()
        return context

    def form_valid(self, form):
        record = form.save(commit=False)
        book = record.book
        book.available_copies -= 1
        book.save()
        record.save()
        return redirect('catalog:member_detail', pk=record.member.pk)


class ReturnBookView(LoginRequiredMixin, View):
    def post(self, request, pk):
        record = get_object_or_404(BorrowRecord, pk=pk)
        if not record.return_date:
            record.return_date = timezone.now().date()
            record.save()

            book = record.book
            book.available_copies += 1
            book.save()

        return redirect('catalog:dashboard')


class DatabaseView(TemplateView):
    template_name = 'catalog/database_view.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '').strip()

        books = Book.objects.all().order_by('title')
        members = Member.objects.all().order_by('name')
        borrow_records = BorrowRecord.objects.select_related('book', 'member').order_by('-borrow_date')

        if query:
            books = books.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query))
            members = members.filter(
                Q(name__icontains=query) |
                Q(email__icontains=query) |
                Q(membership_number__icontains=query)
            )
            borrow_records = borrow_records.filter(
                Q(book__title__icontains=query) |
                Q(member__name__icontains=query) |
                Q(member__membership_number__icontains=query)
            )

        context['books'] = books
        context['members'] = members
        context['borrow_records'] = borrow_records
        context['query'] = query
        return context


class LandingPageView(TemplateView):
    template_name = 'catalog/landing.html'


class UserHomePageView(TemplateView):
    template_name = 'catalog/user_home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['new_releases'] = Book.objects.order_by('-id')[:4]
        trending_books = Book.objects.annotate(
            borrow_count=Count('borrows')
        ).filter(borrow_count__gt=0).order_by('-borrow_count')[:4]

        if len(trending_books) < 4:
            fallback_books = Book.objects.exclude(id__in=[book.id for book in trending_books]).order_by('?')[:4 - len(trending_books)]
            trending_books = list(trending_books) + list(fallback_books)

        context['trending_books'] = trending_books
        context['discover_books'] = Book.objects.all().order_by('?')[:4]
        return context