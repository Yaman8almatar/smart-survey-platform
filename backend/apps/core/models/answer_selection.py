from django.db import models


class AnswerSelection(models.Model):
    """Stores one ticked option of a multiple-answer answer (FR-17)."""

    selection_id = models.BigAutoField(primary_key=True)
    answer = models.ForeignKey(
        "core.Answer",
        on_delete=models.CASCADE,
        related_name="selections",
    )
    option = models.ForeignKey(
        "core.QuestionOption",
        on_delete=models.CASCADE,
        related_name="+",
    )

    class Meta:
        db_table = "answer_selections"
        constraints = [
            models.UniqueConstraint(
                fields=["answer", "option"],
                name="unique_selection_per_answer_option",
            )
        ]
        indexes = [
            models.Index(fields=["option"], name="answer_sel_option_idx"),
        ]

    def __str__(self):
        """Return a readable selection label."""
        return f"Selection {self.selection_id}"
