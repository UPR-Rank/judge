from django.contrib.auth import login

from django.db.models import Q
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.decorators import method_decorator
from django.views import View, generic

from api.models import Division, Institution, Problem, User, UserProfile
from mog.decorators import public_actions_required
from mog.forms import UserProfileForm, UserForm
from mog.gating import user_is_admin


class UserListView(generic.ListView):
    model = User
    template_name = "mog/user/index.html"
    context_object_name = "profiles"
    paginate_by = 30

    def get_queryset(self):
        # Administrators run the site, they do not compete.
        result = UserProfile.sorted_by_ratings().exclude(role="admin")
        if "q" in self.request.GET:
            result = result.filter(
                Q(user__username__icontains=self.request.GET["q"])
                | Q(user__first_name__icontains=self.request.GET["q"])
                | Q(user__last_name__icontains=self.request.GET["q"])
            )
        if self.request.GET.get("institution", "").isdigit():
            result = result.filter(institution_id=self.request.GET["institution"])
        return result

    def get_context_data(self, **kwargs):
        context = super(UserListView, self).get_context_data(**kwargs)
        query = {
            key: self.request.GET[key]
            for key in ("q", "institution")
            if key in self.request.GET
        }
        if query:
            context["query"] = query
        return context


def user_profile(request, user_id):
    user_in_profile = get_object_or_404(User, pk=user_id)
    return render(
        request,
        "mog/user/detail.html",
        {
            "user_in_profile": user_in_profile,
            "ratings": user_in_profile.profile.get_ratings(),
            "divisions": list(Division.objects.values("title", "color", "rating")),
            # Same rule as UserProfile.solved_problems: frozen results stay secret.
            "solved": Problem.objects.filter(
                contest__visible=True,
                submissions__user=user_in_profile,
                submissions__result__name__iexact="accepted",
                submissions__hidden=False,
                submissions__status="normal",
            )
            .distinct()
            .order_by("title"),
        },
    )


@require_http_methods(["GET"])
def users_json(request):
    q = request.GET.get("q", "")
    users = User.objects.filter(
        Q(username__icontains=q)
        | Q(first_name__icontains=q)
        | Q(last_name__icontains=q)
    )
    data = [
        {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "url": (
                user.profile.avatar.url
                if user.profile.avatar
                else "/static/mog/images/avatar.jpg"
            ),
        }
        for user in users[:10]
    ]

    if "callback" in request.GET:
        # Allow cross domain requests
        # TODO: Drop this!!!
        import json
        from django.http import HttpResponse

        callback = request.GET["callback"]
        return HttpResponse(
            "{0}({1})".format(callback, json.dumps(data)),
            content_type="application/javascript",
        )

    return JsonResponse(data=data, safe=False)


class UserEditView(View):
    @method_decorator(public_actions_required)
    @method_decorator(login_required)
    def get(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(User, pk=user_id)
        if request.user != user:
            return HttpResponseForbidden()
        return render(
            request,
            "mog/user/edit.html",
            {
                "user_in_profile": user,
                "user_form": UserForm(instance=user),
                "profile_form": UserProfileForm(instance=user.profile),
            },
        )

    @method_decorator(public_actions_required)
    @method_decorator(login_required)
    def post(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(User, pk=user_id)
        if request.user != user:
            return redirect("mog:index")
        user_form, profile_form = UserForm(
            request.POST, instance=user
        ), UserProfileForm(request.POST, request.FILES, instance=user.profile)
        if not user_form.is_valid() or not profile_form.is_valid():
            return render(
                request,
                "mog/user/edit.html",
                {
                    "user_in_profile": user,
                    "user_form": user_form,
                    "profile_form": profile_form,
                },
            )
        user_form.save()
        profile_form.save()
        if request.user == user:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return redirect("mog:user", user_id=user.pk)


@public_actions_required
@login_required
def user_messages(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if request.user != user:
        return HttpResponseForbidden()
    user.messages_received.update(saw=True)
    return render(
        request,
        "mog/user/messages.html",
        {
            "inbox": user.messages_received.order_by("-date").all(),
            "outbox": user.messages_sent.order_by("-date").all(),
            "user_in_profile": user,
        },
    )


@login_required
def user_teams(request, user_id):
    user_in_profile = get_object_or_404(User, pk=user_id)
    if not user_is_admin(request.user) and request.user != user_in_profile:
        return HttpResponseForbidden()
    return render(
        request,
        "mog/user/teams.html",
        {
            "user_in_profile": user_in_profile,
            "teams": user_in_profile.profile.teams.all().order_by("pk"),
            "institutions": Institution.objects.order_by("name"),
        },
    )
