from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.LandingPageView.as_view(), name='landing'),
    path('landing/', views.LandingPageView.as_view(), name='landing'),
    path('home/', views.UserHomePageView.as_view(), name='user_home'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('member/add/', views.MemberCreateView.as_view(), name='member_add'),
    path('book/add/', views.BookCreateView.as_view(), name='book_add'),
    path('book/<int:pk>/edit/', views.BookUpdateView.as_view(), name='book_edit'),
    path('books/', views.BookListView.as_view(), name='book_list'),
    path('books/<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),
    path('members/', views.MemberListView.as_view(), name='member_list'),
    path('members/profile/', views.MemberListView.as_view(), name='member_profile'),
    path('members/<int:pk>/', views.MemberDetailView.as_view(), name='member_detail'),
    path('database/', views.DatabaseView.as_view(), name='database_view'),
    path('borrow/', views.BorrowBookView.as_view(), name='borrow_book'),
    path('return/<int:pk>/', views.ReturnBookView.as_view(), name='return_book'),
]