from clsdraw import Diagram
from clshelp import hlink, vlink
d = Diagram(454, 600)
d.box("User", 66, 8, kind="ref", w=70, h=22)
s = d.box("Survey", 6, 84, w=190, attrs=[
    "+survey_id : int {id}", "+title : str", "+description : str", "+status : SurveyStatus",
    "+created_at : datetime", "+submitted_at : datetime [0..1]", "+reviewed_at : datetime [0..1]",
    "+rejection_reason : str", "+published_at : datetime [0..1]", "+closed_at : datetime [0..1]",
    "+opens_on : date [0..1]", "+closes_on : date [0..1]", "+target_responses : int [0..1]",
    "+reach_at_publish : int [0..1]", "+shuffle_questions : bool", "+shuffle_options : bool",
    "+invite_token : str [0..1] {unique}"],
    ops=["+clean()", "+submit_for_review()", "+approve(admin_user : User)",
         "+reject(admin_user : User, reason : str)", "+publish()", "+pause()", "+resume()", "+close()",
         "+is_pending_review() : bool", "+is_open_on(day : date) : bool",
         "+has_passed_closing(day : date) : bool", "+can_edit() : bool", "+can_delete() : bool",
         "+can_accept_responses() : bool"])
t = d.box("TargetingCriteria", 262, 84, w=186, attrs=[
    "+criteria_id : int {id}", "+gender : Gender [0..1]", "+age_min : int [0..1]", "+age_max : int [0..1]",
    "+regions : Governorate [0..*]", "+education_levels : Education [0..*]",
    "+occupations : Occupation [0..*]", "+marital_statuses : MaritalStatus [0..*]",
    "+interests : Interest [0..*]"], ops=["+is_open_to_all() : bool"])
yq = 84 + t["h"] + 34
q = d.box("Question", 262, yq, w=186, attrs=[
    "+question_id : int {id}", "+question_text : str", "+question_type : QuestionType", "+is_required : bool",
    "+order_index : int", "+is_attention_check : bool", "+expected_rating : int [0..1]"],
    ops=["+is_choice_based() : bool", "+is_open_text() : bool"])
yo = yq + q["h"] + 52
o = d.box("QuestionOption", 290, yo, w=130, attrs=["+option_id : int {id}", "+option_text : str", "+order_index : int"])
# associations
vlink(d, "User", "Survey", 82, mult_a="1", flip_a=True, mult_b="0..*", flip_b=True,
      label=("creates ▾", 78, 60, "end"))
vlink(d, "User", "Survey", 120, mult_a="0..1", mult_b="0..*", label=("reviews ▾", 124, 60, "start"))
hlink(d, "Survey", "TargetingCriteria", 104, comp="a", mult_a="1", mult_b="0..1", label=("◂ targets", 229, 116, "middle"))
hlink(d, "Survey", "Question", yq + 20, comp="a", mult_a="1", mult_b="0..*", label=("contains ▸", 229, yq + 32, "middle"))
vlink(d, "Question", "QuestionOption", 320, comp="a", mult_a="1", flip_a=True, mult_b="0..*", flip_b=True,
      label=("offers ▾", 316, yo - 24, "end"))
vlink(d, "Question", "QuestionOption", 390, mult_a="0..*", mult_b="0..1", label=("expects ▾", 394, yo - 24, "start"))
ye = 84 + s["h"] + 24
e1 = d.box("SurveyStatus", 6, ye, kind="enum", stereo="enumeration", w=104,
           literals=["DRAFT", "PENDING_REVIEW", "PUBLISHED", "PAUSED", "CLOSED"])
e2 = d.box("QuestionType", 122, ye, kind="enum", stereo="enumeration", w=104,
           literals=["MULTIPLE_CHOICE", "RATING_SCALE", "OPEN_TEXT", "MULTI_SELECT"])
d.h = int(ye + e1["h"] + 8)
d.legend(262, 14, areas=(1,))
print(d.save("cls-d2"), d.h, 84 + s["h"], yo + o["h"])
