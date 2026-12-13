from django.urls import path
from . import views

app_name = 'accounts_app'

urlpatterns = [
    path('login/', views.user_login, name='user_login'),
    path('register/', views.user_register, name='user_register'),
    path('logout/', views.user_logout, name='user_logout'),
    path('reset_password/<int:user_id>/', views.user_reset_password, name='user_reset_password'),
    path('reset_password/', views.user_reset_password, name='user_reset_password_no_id'),
    path('panel/', views.user_dashboard, name='user_dashboard'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('portfolio/', views.portfolio_list, name='portfolio_list'),
    path('portfolio/add/', views.portfolio_add, name='portfolio_add'),
    path('portfolio/<int:item_id>/edit/', views.portfolio_edit, name='portfolio_edit'),
    path('portfolio/<int:item_id>/delete/', views.portfolio_delete, name='portfolio_delete'),
    path('portfolio/<int:item_id>/toggle-featured/', views.portfolio_toggle_featured, name='portfolio_toggle_featured'),
    path('u/<str:username>/portfolio/', views.public_portfolio, name='public_portfolio'),
    path('resume/', views.resume_edit, name='resume_edit'),
    path('resume/u/<str:username>/', views.public_resume, name='public_resume'),
    path('resume/education/add/', views.education_add, name='education_add'),
    path('resume/education/<int:edu_id>/edit/', views.education_edit, name='education_edit'),
    path('resume/education/<int:edu_id>/delete/', views.education_delete, name='education_delete'),
    path('resume/work/add/', views.work_add, name='work_add'),
    path('resume/work/<int:work_id>/edit/', views.work_edit, name='work_edit'),
    path('resume/work/<int:work_id>/delete/', views.work_delete, name='work_delete'),
    path('resume/link/add/', views.link_add, name='link_add'),
    path('resume/link/<int:link_id>/edit/', views.link_edit, name='link_edit'),
    path('resume/link/<int:link_id>/delete/', views.link_delete, name='link_delete'),
    path('freelancers/', views.freelancers_list, name='freelancers_list'),
    path('u/<str:username>/resume/', views.freelancer_profile, name='freelancer_profile'),
    path('u/<str:username>/invite/', views.invite_freelancer, name='invite_freelancer'),
    path('invitations/', views.my_invitations, name='my_invitations'),
    path('review/project/<int:project_id>/', views.submit_review, name='submit_review'),
    path('review/<int:review_id>/edit/', views.edit_review, name='edit_review'),
    path('review/<int:review_id>/delete/', views.delete_review, name='delete_review'),
    path('u/<str:username>/reviews/', views.freelancer_reviews, name='freelancer_reviews'),
]
