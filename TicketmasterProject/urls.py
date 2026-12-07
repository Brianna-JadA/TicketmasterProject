from django.contrib import admin
from django.urls import path
from ticketmaster import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # 4- search the Ticketmaster API
    path('', views.index, name='ticketmaster-index'),

    # 6- CRUD for saved events
    path('saved/', views.saved_list, name='saved-list'),                       # Read
    path('saved/add/', views.save_event, name='saved-add'),                    # Create
    path('saved/<int:pk>/edit/', views.edit_saved, name='saved-edit'),         # Update
    path('saved/<int:pk>/delete/', views.delete_saved, name='saved-delete'),   # Delete
]
