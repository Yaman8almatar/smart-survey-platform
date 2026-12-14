from clsdraw import Diagram
from clshelp import hlink, vlink, t_at_x, t_at_y
d = Diagram(454, 560)
dr = d.box("ResponseDraft", 150, 8, w=150, attrs=[
    "+draft_id : int {id}", "+answers : JSON", "+timings : JSON", "+started_at : datetime",
    "+updated_at : datetime"])
d.box("User", 6, 128, kind="ref", w=60, h=22)
d.box("Survey", 388, 128, kind="ref", w=60, h=22)
r = d.box("Response", 135, 116, w=184, attrs=[
    "+response_id : int {id}", "+started_at : datetime [0..1]", "+submitted_at : datetime",
    "+is_excluded : bool", "+excluded_at : datetime [0..1]", "+snap_age : int [0..1]", "+snap_gender : str",
    "+snap_region : str", "+snap_education : str", "+snap_occupation : str", "+snap_marital_status : str",
    "+snap_interests : str [0..*]"],
    ops=["+add_answer(answer : Answer) : Answer", "+has_open_text_answers() : bool"])
ya = 116 + r["h"] + 46
a = d.box("Answer", 135, ya, w=184, attrs=[
    "+answer_id : int {id}", "+answer_value : str [0..1]", "+rating_value : int [0..1]"],
    ops=["+is_textual() : bool", "+is_rating_based() : bool", "+is_option_based() : bool",
         "+requires_sentiment_analysis() : bool"])
d.box("Question", 6, ya + 30, kind="ref", w=70, h=22)
d.box("QuestionOption", 368, ya + 30, kind="ref", w=80, h=22)
# drafts
ymid = 8 + dr["h"] / 2
d.link(("User", "top", 0.5), ("ResponseDraft", "left", 0.5), via=[(36, ymid)], mult_a="1", flip_a=True,
       mult_b="0..*", label=("saves ▸", 92, ymid - 4, "middle"))
d.link(("ResponseDraft", "right", 0.5), ("Survey", "top", 0.5), via=[(418, ymid)], mult_a="0..*", mult_b="1",
       label=("for ▸", 356, ymid - 4, "middle"))
# responses
hlink(d, "User", "Response", 139, mult_a="1", mult_b="0..*", label=("submits ▸", 100, 151, "middle"))
hlink(d, "Response", "Survey", 139, mult_a="0..*", mult_b="1", label=("◂ receives", 353, 151, "middle"))
vlink(d, "Response", "Answer", 227, comp="a", mult_a="1", flip_a=True, mult_b="0..*", flip_b=True,
      label=("contains ▾", 231, 116 + r["h"] + 26, "start"))
hlink(d, "Question", "Answer", ya + 41, mult_a="1", mult_b="0..*", label=("◂ answers", 105, ya + 53, "middle"))
hlink(d, "Answer", "QuestionOption", ya + 41, mult_a="0..*", mult_b="0..1", label=("◂ chooses", 322, ya + 53, "start"))
yt = ya + 88
d.link(("Answer", "right", t_at_y(d, "Answer", yt)), ("QuestionOption", "bottom", 0.5), via=[(408, yt)],
       mult_a="0..*", flip_a=True, mult_b="0..*", label=("◂ ticks", 350, yt - 4, "middle"))
ys = yt + 34
s = d.box("AnswerSelection", 330, ys, w=118, attrs=["+selection_id : int {id}"])
d.link((365, yt), ("AnswerSelection", "top", t_at_x(d, "AnswerSelection", 365)), dashed=True)
d.note(6, ys, ["snap_* attributes: the respondent's", "profile as it was at submit (FR-04)."])
d.h = int(max(ys + s["h"], ya + a["h"]) + 8)
d.legend(6, 12, areas=(2,))
print(d.save("cls-d3"), d.h)
