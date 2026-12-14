from clsdraw import Diagram
d = Diagram(454, 425, name_size=9.5, member_size=9, label_size=9)
H = 22
A, D5, B, C, D, E = 24, 82, 140, 250, 330, 395
d.box("RespondentProfile", 6, A, w=100, h=H)
d.box("ResponseDraft", 6, D5, w=100, h=H)
d.box("TargetingCriteria", 6, B, w=100, h=H)
d.box("User", 156, A, w=78, h=H)
d.box("Survey", 156, B, w=78, h=H)
d.box("Question", 156, C, w=78, h=H)
d.box("QuestionOption", 156, D, w=78, h=H)
d.box("ResponseQuality", 355, A, w=98, h=H)
d.box("Response", 283, B, w=84, h=H)
d.box("Answer", 283, C, w=84, h=H)
d.box("SentimentAnalysisResult", 329, D, w=124, h=H)
d.box("AnswerSelection", 222, E, w=88, h=H)

# User side
d.link(("RespondentProfile", "right", 0.3), ("User", "left", 0.3), comp="b", mult_a="0..1", mult_b="1",
       label=("◂ has", 124, 43, "middle"))
x_s = 142
p = d.anchor("User", "left", 0.8); q = d.anchor("ResponseDraft", "right", 0.35)
d.link(("User", "left", 0.8), ("ResponseDraft", "right", 0.35), via=[(x_s, p[1]), (x_s, q[1])],
       mult_a="1", flip_a=True, mult_b="0..*", label=("saves ▾", x_s - 4, 66, "end"))
x_f = 128
p = d.anchor("Survey", "left", 0.25); q = d.anchor("ResponseDraft", "right", 0.75)
d.link(("ResponseDraft", "right", 0.75), ("Survey", "left", 0.25), via=[(x_f, q[1]), (x_f, p[1])],
       mult_a="0..*", flip_a=True, mult_b="1", label=("for ▾", x_f - 4, 124, "end"))
d.link(("TargetingCriteria", "right", 0.75), ("Survey", "left", 0.75), comp="b", mult_a="0..1", mult_b="1", flip_b=True,
       label=("targets ▸", 122, 170, "middle"))
d.link(("User", "bottom", 0.3), ("Survey", "top", 0.3), mult_a="1", flip_a=True, mult_b="0..*", flip_b=True,
       label=("creates ▾", 177, 112, "end"))
d.link(("User", "bottom", 0.7), ("Survey", "top", 0.7), mult_a="0..1", mult_b="0..*",
       label=("reviews ▾", 217, 112, "start"))
# Response side
p = d.anchor("Response", "top", 0.25)
d.link(("User", "right", 0.5), ("Response", "top", 0.25), via=[(p[0], d.anchor("User", "right", 0.5)[1])],
       mult_a="1", mult_b="0..*", flip_b=True, label=("submits ▸", 266, 32, "middle"))
d.link(("Survey", "right", 0.5), ("Response", "left", 0.5), mult_a="1", mult_b="0..*",
       label=("receives ▸", 258.5, 164, "middle"))
d.link(("Response", "top", 0.95), ("ResponseQuality", "bottom", (283 + 84 * 0.95 - 355) / 98), comp="a",
       mult_a="1", mult_b="0..1", label=("measured by ▴", 367, 96, "start"))
# questions and answers
d.link(("Survey", "bottom", 0.5), ("Question", "top", 0.5), comp="a", mult_a="1", flip_a=True, mult_b="0..*",
       flip_b=True, label=("contains ▾", 201, 209, "start"))
d.link(("Response", "bottom", 0.5), ("Answer", "top", 0.5), comp="a", mult_a="1", flip_a=True, mult_b="0..*",
       flip_b=True, label=("contains ▾", 329, 209, "start"))
d.link(("Question", "right", 0.5), ("Answer", "left", 0.5), mult_a="1", flip_a=True, mult_b="0..*", flip_b=True,
       label=("◂ answers", 258.5, 257, "middle"))
d.link(("Question", "bottom", 0.3), ("QuestionOption", "top", 0.3), comp="a",
       mult_a="1", flip_a=True, mult_b="0..*", flip_b=True, label=("offers ▾", 177, 293, "end"))
d.link(("Question", "bottom", 0.7), ("QuestionOption", "top", 0.7),
       mult_a="0..*", mult_b="0..1", label=("expects ▾", 217, 293, "start"))
pa = d.anchor("Answer", "bottom", 0.12); pq = d.anchor("QuestionOption", "right", 0.5)
d.link(("Answer", "bottom", 0.12), ("QuestionOption", "right", 0.5), via=[(pa[0], pq[1])],
       mult_a="0..*", mult_b="0..1", flip_b=True, label=("◂ chooses", 262, pq[1] - 3, "middle"))
pa = d.anchor("Answer", "bottom", 0.4); pb = d.anchor("QuestionOption", "bottom", 0.8)
yt = D + H + 20
d.link(("Answer", "bottom", 0.4), ("QuestionOption", "bottom", 0.8), via=[(pa[0], yt), (pb[0], yt)],
       mult_a="0..*", mult_b="0..*", label=("◂ ticks", 280, yt - 3, "middle"))
d.link((266, yt), ("AnswerSelection", "top", (266 - 222) / 88), dashed=True)
pa = d.anchor("Answer", "bottom", 0.85)
d.link(("Answer", "bottom", 0.85), ("SentimentAnalysisResult", "top", (pa[0] - 329) / 124), comp="a",
       mult_a="1", mult_b="0..1", label=("analysed by ▾", pa[0] + 4, 303, "start"))
d.legend(6, 330)
print(d.save("cls-overview"))
