from django.urls import path

from . import views

app_name = 'workshops'

urlpatterns = [
    path('', views.workshop_list, name='list'),
    path('my-workshops/', views.my_workshops, name='my_workshops'),
    path('workshops/new/', views.workshop_create, name='create'),
    path('workshops/<int:pk>/', views.workshop_detail, name='detail'),
    path('workshops/<int:pk>/edit/', views.workshop_update, name='update'),
    path('workshops/<int:pk>/delete/', views.workshop_delete, name='delete'),
    path('workshops/<int:pk>/register/', views.toggle_registration, name='toggle_registration'),
    path('proposals/', views.proposal_list, name='proposals'),
    path('proposals/submit/', views.proposal_submit, name='proposal_submit'),
    path('manage/login/', views.admin_login_view, name='admin_login'),
    path('manage/', views.admin_dashboard, name='admin_dashboard'),
    path('manage/proposals/<int:pk>/action/', views.admin_proposal_action, name='admin_proposal_action'),
    path('manage/users/<int:user_id>/action/', views.admin_user_action, name='admin_user_action'),
]
