from django.db.models import Count
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View, generic
from django.views.decorators.http import require_http_methods

from api.models import Checker, Compiler, Contest, Problem, Tag
from mog.forms import ProblemForm
from mog.gating import (
    contest_actions_are_blocked_for_user,
    is_admin_or_judge_for_problem,
    user_is_admin,
)
from mog.samples import (
    get_tests,
    handle_remove_test,
    handle_tests,
    test_content,
)
from mog.model_helpers.contest import (
    can_create_problem_in_contest,
    get_all_contests_a_user_can_create_problems_in,
)
from mog.model_helpers.problem import add_stats, add_user_status, solved_submissions


@login_required
@require_http_methods(["POST"])
def remove_problem(request, problem_id):
    problem = get_object_or_404(Problem, pk=problem_id)
    if not user_is_admin(request.user):
        return HttpResponseForbidden()
    problem.delete()
    msg = 'Problem "{0}" removed successfully!'.format(problem.title)
    messages.success(request, msg, extra_tags="success")
    return redirect("mog:contest_problems", contest_id=problem.contest_id)


@login_required
@require_http_methods(["POST"])
def remove_test(request, problem_id):
    problem = get_object_or_404(Problem, pk=problem_id)
    if not is_admin_or_judge_for_problem(request.user, problem):
        return HttpResponseForbidden()
    folder, test = request.POST.get("folder"), request.POST.get("test")
    if folder not in ["inputs", "outputs", "sample inputs", "sample outputs"]:
        msg = 'Invalid folder value, it mus be one of: "inputs", "outputs", "sample inputs", "sample outputs"'
        messages.success(request, msg, extra_tags="danger")
    elif not test:
        msg = "Test name not provided!"
        messages.success(request, msg, extra_tags="danger")
    else:
        msg = 'Test "%s/%s" removed successfully!' % (folder, test)
        messages.success(request, msg, extra_tags="success")
        handle_remove_test(problem, folder, test)
    return redirect("mog:problem_tests", problem_id=problem.id)


@login_required
def view_test(request, problem_id):
    problem = get_object_or_404(Problem, pk=problem_id)
    if not is_admin_or_judge_for_problem(request.user, problem):
        return HttpResponseForbidden()
    folder = request.GET.get("folder")
    test = request.GET.get("test")
    content = test_content(problem, folder, test)
    if not content:
        raise Http404()
    return render(
        request,
        "mog/test/view.html",
        {"folder": folder, "test": test, "problem": problem, "content": content},
    )


def problem_context(request, problem):
    """Everything the problem page needs: statement, editor and own submissions."""
    si_folder, so_folder = "sample inputs", "sample outputs"
    si = [
        test_content(problem, si_folder, test) for test in get_tests(problem, si_folder)
    ]
    so = [
        test_content(problem, so_folder, test) for test in get_tests(problem, so_folder)
    ]
    contest, user = problem.contest, request.user
    siblings = list(contest.get_problems)
    add_user_status(siblings, user)
    add_stats([problem])
    index = siblings.index(problem)

    submissions = []
    clock = contest if contest.is_running else None
    if user.is_authenticated:
        submissions = (
            problem.submissions.filter(user=user)
            .select_related("result", "compiler", "instance__contest", "user")
            .order_by("-pk")[:20]
        )
        instance = contest.registration(user)
        if instance and instance.is_running:
            clock = instance

    return {
        "problem": problem,
        "samples": list(zip(si, so)),
        "siblings": siblings,
        "previous": siblings[index - 1] if index else None,
        "next_problem": siblings[index + 1] if index + 1 < len(siblings) else None,
        "compilers": Compiler.objects.filter(active=True).order_by("name"),
        "problem_compilers": [
            {
                "name": compiler.name,
                "time": problem.time_limit_for_compiler(compiler),
                "memory": problem.memory_limit_for_compiler(compiler),
            }
            for compiler in problem.compilers.order_by("name")
        ],
        "submissions": submissions,
        "clock": clock,
        "blocked": contest_actions_are_blocked_for_user(contest, user),
    }


def problem(request, problem_id, slug):
    problem = get_object_or_404(Problem, pk=problem_id)
    if not problem.contest.can_be_seen_by(request.user):
        raise Http404()
    if problem.slug != slug:
        return redirect(
            "mog:problem", problem_id=problem_id, slug=problem.slug, permanent=True
        )
    return render(request, "mog/problem/detail.html", problem_context(request, problem))


class ProblemTestsView(View):
    @method_decorator(login_required)
    def get(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()
        return render(
            request,
            "mog/problem/tests.html",
            {
                "problem": problem,
                "sample_inputs": get_tests(problem, "sample inputs"),
                "sample_outputs": get_tests(problem, "sample outputs"),
                "inputs": get_tests(problem, "inputs"),
                "outputs": get_tests(problem, "outputs"),
            },
        )

    @method_decorator(login_required)
    def post(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()
        handle_tests(problem, request.FILES.getlist("sample_inputs"), "sample inputs")
        handle_tests(problem, request.FILES.getlist("sample_outputs"), "sample outputs")
        handle_tests(problem, request.FILES.getlist("inputs"), "inputs")
        handle_tests(problem, request.FILES.getlist("outputs"), "outputs")
        return redirect("mog:problem_tests", problem_id=problem.id)


class ProblemEditView(View):
    @method_decorator(login_required)
    def get(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()

        # NOTE(leandro): Get all contest ids that the current user has
        # access. Use a trick to convert to queryset from the contest
        # ids list that will be used in the form as choices for the
        # contest field.
        contest_ids = get_all_contests_a_user_can_create_problems_in(request.user)
        contests_queryset = Contest.objects.filter(pk__in=contest_ids)

        form = ProblemForm(instance=problem)
        form.fields["contest"].queryset = contests_queryset

        return render(
            request,
            "mog/problem/edit.html",
            {
                "form": form,
                "problem": problem,
            },
        )

    @method_decorator(login_required)
    def post(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()

        form = ProblemForm(request.POST, instance=problem)
        if not form.is_valid():
            return render(
                request,
                "mog/problem/edit.html",
                {
                    "form": form,
                    "problem": problem,
                },
            )

        data = form.cleaned_data
        if not can_create_problem_in_contest(request.user, data["contest"]):
            return HttpResponseForbidden()

        problem.title = data["title"]
        problem.body = data["body"]
        problem.input = data["input"]
        problem.output = data["output"]
        problem.hints = data["hints"]
        problem.time_limit = data["time_limit"]
        problem.memory_limit = data["memory_limit"]
        problem.multiple_limits = data["multiple_limits"]
        problem.position = data["position"]
        problem.balloon = data["balloon"]
        problem.letter_color = data["letter_color"]
        problem.contest = data["contest"]
        problem.tags.set(data["tags"])
        problem.compilers.set(data["compilers"])
        problem.save()

        return redirect("mog:problem", problem_id=problem.id, slug=problem.slug)


class ProblemListView(generic.ListView):
    paginate_by = 30
    template_name = "mog/problem/index.html"

    def visible_problems(self):
        """Problems this user may list, before any search or filter."""
        admin = user_is_admin(self.request.user)
        problems = Problem.get_visible_problems(admin).all()
        if not admin:
            problems = problems.filter(contest__start_date__lte=timezone.now())
        return problems

    def get_queryset(self):
        params, user = self.request.GET, self.request.user
        problems = self.visible_problems().select_related("contest")

        tag = Tag.objects.filter(name=params.get("tag")).first()
        if tag:
            problems = problems.filter(tags=tag)

        if params.get("q"):
            problems = problems.filter(title__icontains=params["q"])

        status = params.get("status")
        if user.is_authenticated and status in ["solved", "attempted", "todo"]:
            solved = solved_submissions(user).values("problem")
            tried = user.submissions.values("problem")
            if status == "solved":
                problems = problems.filter(id__in=solved)
            elif status == "attempted":
                problems = problems.filter(id__in=tried).exclude(id__in=solved)
            else:
                problems = problems.exclude(id__in=tried)

        order_by = ["-contest__start_date", "position"]
        if params.get("sort") == "points" and params.get("mode") in ["asc", "desc"]:
            order_by.insert(0, "points" if params["mode"] == "asc" else "-points")
        return problems.order_by(*order_by)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user, visible = self.request.user, self.visible_problems()
        problems = list(context["problem_list"])
        add_user_status(problems, user)
        add_stats(problems)
        context["problem_list"] = problems

        context["query"] = {
            key: self.request.GET[key]
            for key in ["q", "tag", "status", "sort", "mode"]
            if self.request.GET.get(key)
        }
        context["tags"] = (
            Tag.objects.filter(problems__in=visible)
            .annotate(num_problems=Count("problems"))
            .order_by("-num_problems", "name")
        )
        context["num_visible"] = visible.count()
        if user.is_authenticated:
            context["num_solved"] = visible.filter(
                id__in=solved_submissions(user).values("problem")
            ).count()
        running, coming, _ = Contest.get_all_contests(user)
        context["running_contests"] = running[:5]
        context["coming_contests"] = coming[:5]
        return context


class ProblemCheckerView(View):
    @method_decorator(login_required)
    def get(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()

        checkers = Checker.objects.annotate(num_problems=Count("problem")).order_by(
            "-num_problems"
        )

        return render(
            request,
            "mog/problem/checker.html",
            {"problem": problem, "checkers": checkers},
        )

    @method_decorator(login_required)
    def post(self, request, problem_id, *args, **kwargs):
        problem = get_object_or_404(Problem, pk=problem_id)
        if not is_admin_or_judge_for_problem(request.user, problem):
            return HttpResponseForbidden()

        checker_id = request.POST.get("checker")
        checker = get_object_or_404(Checker, pk=int(checker_id))
        problem.checker = checker
        problem.save()

        return redirect("mog:problem", problem_id=problem.id, slug=problem.slug)
