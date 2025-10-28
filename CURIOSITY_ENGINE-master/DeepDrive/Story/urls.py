from django.urls import path
from . import views

urlpatterns = [
    path('', views.story_home, name='story_home'),
    path('win/', views.win, name='win'),
    path('lose/', views.lose, name='lose'),
    path('debrief/', views.debrief, name='debrief'),
    path('details/<str:item_type>/<path:item_name>/', views.get_details, name='get_details'),
]