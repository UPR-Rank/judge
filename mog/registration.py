from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext as _
from django_registration.backends.activation.views import (
    RegistrationView as ActivationRegistrationView,
)
from django_registration.backends.one_step.views import (
    RegistrationView as OneStepRegistrationView,
)

from mog.forms import MOGRegistrationForm, MOGRegistrationFormWithTurnstile
from palantir.utils import get_client_ip_from_request

# A whole classroom can share one public address, so this leaves room for it.
ACCOUNTS_PER_IP = 40
WINDOW = 60 * 60


class OpenRegistrationView(OneStepRegistrationView):
    """No captcha and no activation e-mail: the user is logged in right away."""

    form_class = MOGRegistrationForm
    success_url = "/"

    def form_valid(self, form):
        key = "open-registration:%s" % get_client_ip_from_request(self.request).strip()
        cache.add(key, 0, WINDOW)
        if cache.get(key, 0) >= ACCOUNTS_PER_IP:
            form.add_error(
                None,
                _("Too many accounts created from your network. Try again later."),
            )
            return self.form_invalid(form)
        response = super().form_valid(form)
        try:
            cache.incr(key)
        except ValueError:  # the window expired in between
            pass
        return response


activation = ActivationRegistrationView.as_view(
    form_class=MOGRegistrationFormWithTurnstile
)
open_registration = OpenRegistrationView.as_view()


def register(request):
    view = open_registration if settings.OPEN_REGISTRATION else activation
    return view(request)
