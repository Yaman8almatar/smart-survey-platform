"""Low-level class diagram, page 2: the 12 classes with their main attributes and operations (abridged),
in a 3 x 4 grid by subject area; the relationships are on page 1 (cls-overview)."""
from clsdraw import Diagram, tw

W = 454
d = Diagram(W, 700, name_size=9.5, member_size=8.5, label_size=8.5)
GAP_X, GAP_Y = 8, 9
CW = [148, 0, 150]
CW[1] = W - 6 - 2 * GAP_X - CW[0] - CW[2]
X = [3, 3 + CW[0] + GAP_X, 3 + CW[0] + CW[1] + 2 * GAP_X]

C = {
 "User": (["+user_id : int {id}", "+name : str", "+email : str {unique}", "+user_type : UserType",
           "+account_status : AccountStatus", "+email_verified : bool"],
          ["+activate()", "+suspend()", "+mark_deleted()"]),
 "Survey": (["+survey_id : int {id}", "+title : str", "+status : SurveyStatus", "+opens_on : date [0..1]",
             "+closes_on : date [0..1]", "+target_responses : int [0..1]", "+invite_token : str [0..1]"],
            ["+submit_for_review()", "+approve(admin_user)", "+reject(admin_user, reason)", "+publish()",
             "+pause() / resume() / close()", "+can_accept_responses() : bool"]),
 "Response": (["+response_id : int {id}", "+started_at : datetime [0..1]", "+submitted_at : datetime",
               "+is_excluded : bool", "+snap_* : profile at submit"],
              ["+add_answer(answer) : Answer", "+has_open_text_answers() : bool"]),
 "RespondentProfile": (["+age : int", "+gender : Gender", "+region : Governorate [0..1]",
                        "+interests : Interest [0..*]", "+education, occupation,", "  marital_status [0..1]"],
                       ["+update_profile(...)", "+is_complete() : bool", "+completion_percent() : int"]),
 "TargetingCriteria": (["+gender : Gender [0..1]", "+age_min, age_max : int [0..1]",
                        "+regions : Governorate [0..*]", "+interests : Interest [0..*]",
                        "+education_levels, occupations,", "  marital_statuses [0..*]"],
                       ["+is_open_to_all() : bool"]),
 "ResponseDraft": (["+draft_id : int {id}", "+answers : JSON", "+timings : JSON", "+started_at : datetime",
                    "+updated_at : datetime"], None),
 "ResponseQuality": (["+timings : JSON", "+active_ms : int [0..1]", "+attention_total : int",
                      "+attention_failed : int", "+rating_all_same : bool", "+device_hash : str",
                      "+signals_ok : bool"], None),
 "Question": (["+question_text : str", "+question_type : QuestionType", "+is_required : bool",
               "+order_index : int", "+is_attention_check : bool", "+expected_rating : int [0..1]"],
              ["+is_choice_based() : bool", "+is_open_text() : bool"]),
 "Answer": (["+answer_value : str [0..1]", "+rating_value : int [0..1]"],
            ["+is_textual() : bool", "+is_rating_based() : bool", "+is_option_based() : bool",
             "+requires_sentiment_analysis() : bool"]),
 "SentimentAnalysisResult": (["+sentiment_label :", "  SentimentLabel [0..1]", "+sentiment_score : float [0..1]",
                              "+status : AnalysisStatus", "+attempts : int", "+model_id : str"],
                             ["+mark_completed(label, score, ...)", "+mark_failed(error_code)",
                              "+mark_skipped(error_code)", "+schedule_retry(at)"]),
 "QuestionOption": (["+option_text : str", "+order_index : int"], None),
 "AnswerSelection": (["+selection_id : int {id}"], None),
}
GRID = [["User", "Survey", "Response"],
        ["RespondentProfile", "TargetingCriteria", "ResponseDraft"],
        ["ResponseQuality", "Question", "Answer"],
        ["SentimentAnalysisResult", "QuestionOption", "AnswerSelection"]]
# measure every box once, then place rows on a common top line
heights = {}
for k, (a, o) in C.items():
    heights[k] = d.box(k, 0, 0, w=100, attrs=a, ops=o)["h"]
y = 4
for row in GRID:
    for c, k in enumerate(row):
        a, o = C[k]
        d.box(k, X[c], y, w=CW[c], attrs=a, ops=o)
    y += max(heights[k] for k in row) + GAP_Y
# abridgement note under the grid
n = d.note(3, y - 4, ["Abridged view: some timestamps and helper methods are left out; every member is in the detailed views",
                      "(Appendix B.1.1). Relationships and multiplicities: page 1. Enumeration values: backend/core/enums.py."], w=W - 6)
d.legend(3, y - 4 + n["h"] + 8, cols=4, colw=113)
d.h = int(y - 4 + n["h"] + 8 + 14)
print(d.save("cls-classes"), "height", d.h)
