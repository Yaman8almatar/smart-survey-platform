"""TASK-75 (D): number fields are digits-only text fields, so Arabic browsers show 0-9."""

import pytest

from apps.surveys.forms import SurveyForm, TargetingListsForm
from apps.users.forms import RespondentRegistrationForm

FIELDS = [
    (SurveyForm, "target_responses"),
    (TargetingListsForm, "age_min"),
    (RespondentRegistrationForm, "age"),
]


@pytest.mark.parametrize("form_class, name", FIELDS)
def test_the_field_renders_as_a_numeric_text_input(form_class, name):
    html = str(form_class()[name])

    assert 'inputmode="numeric"' in html
    assert 'pattern="[0-9]*"' in html
    assert 'type="number"' not in html
    assert 'type="text"' in html


def test_the_age_bound_keeps_its_placeholder():
    assert 'placeholder="Any"' in str(TargetingListsForm()["age_max"])


@pytest.mark.parametrize("form_class, name", FIELDS)
def test_twelve_is_accepted_and_letters_are_refused(form_class, name):
    field = form_class().fields[name]

    assert field.clean("12") == 12
    with pytest.raises(Exception) as error:
        field.clean("abc")
    assert "Enter a whole number." in str(error.value)
