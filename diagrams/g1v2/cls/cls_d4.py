from clsdraw import Diagram
from clshelp import vlink
d = Diagram(454, 520)
d.box("Response", 56, 8, kind="ref", w=100, h=22)
d.box("Answer", 292, 8, kind="ref", w=100, h=22)
q = d.box("ResponseQuality", 6, 76, w=200, attrs=[
    "+quality_id : int {id}", "+timings : JSON", "+active_ms : int [0..1]", "+attention_total : int",
    "+attention_failed : int", "+rating_count : int", "+rating_all_same : bool", "+device_hash : str",
    "+signals_ok : bool"])
s = d.box("SentimentAnalysisResult", 226, 76, w=222, attrs=[
    "+result_id : int {id}", "+sentiment_label : SentimentLabel [0..1]", "+sentiment_score : float [0..1]",
    "+status : AnalysisStatus", "+analyzed_at : datetime [0..1]", "+attempts : int",
    "+next_attempt_at : datetime [0..1]", "+locked_at : datetime [0..1]", "+error_code : str",
    "+language : str", "+model_id : str"],
    ops=["+mark_completed(label : SentimentLabel,", "    score : float, analyzed_at : datetime,",
         "    language : str, model_id : str)", "+mark_failed(error_code : str)", "+mark_skipped(error_code : str)",
         "+schedule_retry(next_attempt_at : datetime)"])
vlink(d, "Response", "ResponseQuality", 106, comp="a", mult_a="1", flip_a=True, mult_b="0..1", flip_b=True,
      label=("measured by ▾", 110, 52, "start"))
vlink(d, "Answer", "SentimentAnalysisResult", 342, comp="a", mult_a="1", flip_a=True, mult_b="0..1", flip_b=True,
      label=("analysed by ▾", 346, 52, "start"))
ys = 76 + q["h"] + 48
d.box("Survey", 56, ys, kind="ref", w=100, h=22)
vlink(d, "ResponseQuality", "Survey", 106, mult_a="0..*", flip_a=True, mult_b="1", flip_b=True,
      label=("for ▾", 110, ys - 20, "start"))
d.note(6, ys + 46, ["FR-04 evidence only: facts, no quality", "flag or score is stored (P-01).",
                    "signals_ok: the app's evidence was", "complete and consistent.",
                    "The survey link is a copy of the", "response's survey, kept for the", "same-device index."])
ye = 76 + s["h"] + 24
e1 = d.box("AnalysisStatus", 226, ye, kind="enum", stereo="enumeration", w=104,
           literals=["PENDING", "RUNNING", "COMPLETED", "FAILED", "SKIPPED"])
e2 = d.box("SentimentLabel", 344, ye, kind="enum", stereo="enumeration", w=104,
           literals=["POSITIVE", "NEGATIVE", "NEUTRAL"])
d.h = int(max(ye + e1["h"], ys + 46 + d.notes[-1]["h"]) + 8)
d.legend(172, 15, areas=(3,))
print(d.save("cls-d4"), d.h)
