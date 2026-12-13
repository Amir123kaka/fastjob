from django.urls import path
from . import views

app_name = 'projects_app'

urlpatterns = [
    path('', views.projects_list, name='projects_list'),
    path('detail/<int:pk>/', views.project_detail, name='project_detail'),
    path('proposal/submit/<int:project_id>/', views.submit_proposal, name='submit_proposal'),
    path('project/<int:project_id>/proposals/', views.project_proposals, name='project_proposals'),
    path('proposal/<int:proposal_id>/accept/', views.accept_proposal, name='accept_proposal'),
    path('proposal/<int:proposal_id>/reject/', views.reject_proposal, name='reject_proposal'),
    path('project/<int:project_id>/status/<str:new_status>/', views.change_project_status, name='change_project_status'),
    path('project/create/', views.create_project, name='create_project'),
    path('project/<int:project_id>/settlement/request/', views.request_settlement, name='request_settlement'),
    path('project/<int:project_id>/settlement/approve/', views.approve_settlement, name='approve_settlement'),
    path('project/<int:project_id>/settlement/reject/', views.reject_settlement, name='reject_settlement'),
    path('dev/seed/', views.dev_seed, name='dev_seed'),
]
