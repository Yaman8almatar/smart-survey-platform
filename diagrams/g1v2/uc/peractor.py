import sys; sys.path.insert(0, '.')
from ucdraw import Fig, fan_reach, wrap
FULL = {
 1: "Register as respondent (with email confirmation)", 2: "Manage demographic profile",
 3: "Browse matching surveys", 4: "Answer survey (draft and resume, entry by invitation link)",
 5: "View notifications", 6: "View answered surveys",
 7: "Register as provider (with email confirmation)",
 8: "Create and edit survey (question types, order, preview, attention checks, shuffled order)",
 9: "Create survey from template or copy", 10: "Define targeting and preview reach",
 11: "Manage survey lifecycle (submit, schedule, pause, resume, close, share invitation link)",
 12: "View analytics (quality, sentiment, filters, completion, responses one by one)", 13: "Export results",
 14: "Review survey (approve, or reject with a reason)", 15: "Manage users (suspend, activate, soft delete)",
 16: "View system reports"}
def items(nums, width):
    return [(f"UC{n:02d}", wrap(f"UC-{n:02d}", FULL[n], width)) for n in nums]
def build(stem, actor, nums, mail_to, W, H, spacing, near, far, rx, ry, width):
    n = len(nums)
    top = 28 + ry
    H = int(top + (n - 1) * spacing + ry + 14)
    f = Fig(W, H)
    ys = [top + i * spacing for i in range(n)]
    ay = (ys[0] + ys[-1]) / 2
    f.set_box(56, 6, W - 74 if mail_to else W - 20, H - 6)
    f.actor("X", 26, ay, actor)
    fan_reach(f, "X", items(nums, width), 26, ay, ys, near, far, +1, rx, ry)
    if mail_to:
        f.actor("M", W - 30, ys[0] + 4, "Email\nService")
        f.link("M", mail_to)
    print(stem, f.save(stem, font=9))
build("uc-respondent", "Respondent", range(1, 7), "UC01", 454, 0, 62, 124, 206, 86, 25, 22)
build("uc-provider", "Service\nprovider", range(7, 14), "UC07", 454, 0, 74, 134, 236, 98, 30, 27)
build("uc-admin", "Admin", range(14, 17), None, 330, 0, 74, 130, 176, 92, 26, 24)
