from django.db.models import Prefetch

from apps.core.models import Question, QuestionOption


class QuestionRepository:
    """Provides database access for survey questions and options."""

    def save(self, question):
        """Persist a survey question."""
        question.save()
        return question

    def find_by_id(self, question_id):
        """Return a question by its primary key."""
        return Question.objects.filter(question_id=question_id).first()

    def find_by_survey_id(self, survey_id):
        """Return questions belonging to a survey."""
        return Question.objects.filter(survey_id=survey_id)

    def lock_by_survey_id(self, survey_id):
        """Return a survey's questions locked for update (call inside a transaction)."""
        return list(Question.objects.select_for_update().filter(survey_id=survey_id))

    def renumber(self, questions):
        """Save order_index 0, 1, 2... in the given order of questions."""
        for index, question in enumerate(questions):
            question.order_index = index
        Question.objects.bulk_update(questions, ["order_index"])

    def find_by_survey_id_with_options(self, survey_id):
        """Return questions belonging to a survey with options prefetched."""
        return Question.objects.filter(survey_id=survey_id).prefetch_related(
            Prefetch("options", queryset=QuestionOption.objects.order_by("order_index", "option_id"))
        )

    def count_attention_checks(self, survey_id):
        """Return how many attention-check questions a survey holds."""
        return Question.objects.filter(survey_id=survey_id, is_attention_check=True).count()

    def update(self, question):
        """Persist changes to a question."""
        question.save()
        return question

    def delete(self, question_id):
        """Delete a question by primary key."""
        return Question.objects.filter(question_id=question_id).delete()

    def save_option(self, option):
        """Persist a multiple-choice question option."""
        option.save()
        return option

    def find_options_by_question_id(self, question_id):
        """Return options belonging to a question."""
        return QuestionOption.objects.filter(question_id=question_id)
