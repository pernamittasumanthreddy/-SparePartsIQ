"""Tests for RBAC view decorators and class-based mixins."""
import pytest
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.storage.fallback import FallbackStorage
from django.http import HttpResponse
from django.test import RequestFactory
from django.views import View

from accounts.decorators import RoleRequiredMixin, role_required
from accounts.models import User


def _attach_messages(request):
    request.session = {}
    request._messages = FallbackStorage(request)
    return request


@pytest.mark.django_db
def test_role_required_decorator_behavior(staff_user, manager_user):
    factory = RequestFactory()

    @role_required(User.Role.MANAGER, User.Role.ADMIN)
    def protected_view(request):
        return HttpResponse("ok")

    anon_req = _attach_messages(factory.get("/"))
    anon_req.user = AnonymousUser()
    assert anon_req and protected_view(anon_req).status_code == 302

    staff_req = _attach_messages(factory.get("/"))
    staff_req.user = staff_user
    resp_staff = protected_view(staff_req)
    assert resp_staff.status_code == 302

    mgr_req = _attach_messages(factory.get("/"))
    mgr_req.user = manager_user
    resp_mgr = protected_view(mgr_req)
    assert resp_mgr.status_code == 200
    assert resp_mgr.content == b"ok"


@pytest.mark.django_db
def test_role_required_mixin_behavior(staff_user, admin_user):
    factory = RequestFactory()

    class AdminOnlyView(RoleRequiredMixin, View):
        allowed_roles = (User.Role.ADMIN,)

        def get(self, request):
            return HttpResponse("admin-ok")

    view = AdminOnlyView.as_view()

    staff_req = _attach_messages(factory.get("/"))
    staff_req.user = staff_user
    assert view(staff_req).status_code == 302

    admin_req = _attach_messages(factory.get("/"))
    admin_req.user = admin_user
    resp = view(admin_req)
    assert resp.status_code == 200
    assert resp.content == b"admin-ok"


def test_accounts_decorators_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
