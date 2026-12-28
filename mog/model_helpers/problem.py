from django.db.models import Count, Q

from api.models import Problem, Submission


def solved_submissions(user):
    """Accepted submissions of `user`, without those whose result is still secret."""
    return Submission.objects.filter(
        user=user, result__name__iexact="accepted"
    ).exclude(status="death")


def add_user_status(problems, user):
    """Set `user_status` ("solved", "attempted" or None) on each problem."""
    tried, solved = set(), set()
    if user.is_authenticated:
        ids = [problem.id for problem in problems]
        tried = set(
            user.submissions.filter(problem__in=ids).values_list(
                "problem_id", flat=True
            )
        )
        solved = set(
            solved_submissions(user)
            .filter(problem__in=ids)
            .values_list("problem_id", flat=True)
        )
    for problem in problems:
        problem.user_status = (
            "solved"
            if problem.id in solved
            else "attempted" if problem.id in tried else None
        )


def add_stats(problems):
    """Set `accepted`, `total` and `acceptance` (percent or None) on each problem."""
    visible = Q(submissions__hidden=False, submissions__status="normal") & (
        Q(submissions__instance=None) | Q(submissions__instance__contest__visible=True)
    )
    accepted = visible & Q(submissions__result__name__iexact="accepted")
    stats = {
        row["id"]: row
        for row in Problem.objects.filter(id__in=[p.id for p in problems])
        .values("id")
        .annotate(
            total=Count("submissions", filter=visible),
            accepted=Count("submissions", filter=accepted),
        )
    }
    for problem in problems:
        row = stats[problem.id]
        problem.total, problem.accepted = row["total"], row["accepted"]
        problem.acceptance = (
            100 * problem.accepted / problem.total if problem.total else None
        )
