from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("conversations", views.ConversationViewSet, basename="conversation")

urlpatterns = [
    path("ask/", views.AskView.as_view()),
    path("usage/", views.UsageView.as_view()),
    path("", include(router.urls)),
]
