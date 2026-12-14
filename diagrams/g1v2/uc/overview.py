import sys; sys.path.insert(0, '.')
from ucdraw import Fig, fan_reach, wrap
N = {1: "Register as respondent", 2: "Manage demographic profile", 3: "Browse matching surveys", 4: "Answer survey",
     5: "View notifications", 6: "View answered surveys", 7: "Register as provider", 8: "Create and edit survey",
     9: "Create survey from template or copy", 10: "Define targeting and preview reach", 11: "Manage survey lifecycle",
     12: "View analytics", 13: "Export results", 14: "Review survey", 15: "Manage users", 16: "View system reports"}
def items(nums, width=20):
    return [(f"UC{n:02d}", wrap(f"UC-{n:02d}", N[n], width)) for n in nums]
W, H = 480, 480
f = Fig(W, H)
f.set_box(58, 8, 422, 472)
f.actor("R", 26, 162, "Respondent")
f.actor("A", 26, 392, "Admin")
f.actor("P", 454, 299, "Service\nprovider")
f.actor("M", 454, 52, "Email\nService")
fan_reach(f, "R", items(range(1, 7)), 26, 162, [50 + i * 45 for i in range(6)], 103, 150, +1, 64, 20)
fan_reach(f, "A", items(range(14, 17)), 26, 392, [346, 394, 442], 103, 138, +1, 64, 20)
fan_reach(f, "P", items(range(7, 14)), 454, 309, [136 + i * 52 for i in range(7)], 103, 172, -1, 64, 20)
f.link("M", "UC01"); f.link("M", "UC07")
print("problems:", f.save("uc-overview", font=9))
