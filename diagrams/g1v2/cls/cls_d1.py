from clsdraw import Diagram
d = Diagram(454, 400)
d.box("AbstractUser", 38, 8, name="AbstractUser (Django)", kind="ref", h=22, w=120)
u = d.box("User", 6, 66, w=184, attrs=[
    "+user_id : int {id}", "+name : str", "+email : str {unique}", "+user_type : UserType",
    "+account_status : AccountStatus", "+is_active : bool", "+email_verified : bool", "+created_at : datetime"],
    ops=["+activate()", "+suspend()", "+mark_deleted()"])
r = d.box("RespondentProfile", 262, 66, w=186, attrs=[
    "+profile_id : int {id}", "+age : int", "+gender : Gender", "+region : Governorate [0..1]",
    "+interests : Interest [0..*]", "+education : Education [0..1]", "+occupation : Occupation [0..1]",
    "+marital_status : MaritalStatus [0..1]", "+updated_at : datetime"],
    ops=["+clean()", "+update_profile(age, gender, region,", "      interests, education,",
         "      occupation, marital_status)", "+is_complete() : bool", "+completion_percent() : int"])
d.link(("User", "top", 0.5), ("AbstractUser", "bottom", (6 + 92 - 38) / 120), gen=True)
d.link(("RespondentProfile", "left", 0.12), ("User", "right", 0.12 * r["h"] / u["h"]), comp="b",
       mult_a="0..1", mult_b="1", label=("has ▸", 226, 66 + 0.12 * r["h"] + 12, "middle"))
y = 66 + max(u["h"], r["h"]) + 26
e1 = d.box("UserType", 6, y, kind="enum", stereo="enumeration", literals=["SERVICE_PROVIDER", "RESPONDENT", "ADMIN"], w=112)
e2 = d.box("AccountStatus", 126, y, kind="enum", stereo="enumeration", literals=["ACTIVE", "SUSPENDED", "DELETED"], w=96)
e3 = d.box("Gender", 230, y, kind="enum", stereo="enumeration", literals=["MALE", "FEMALE", "ANY"], w=70)
d.note(312, y, ["Code lists in", "backend/core/enums.py:", "Governorate (15 values)", "Interest (12)", "Education (7)",
                "Occupation (9)", "MaritalStatus (5)"])
d.h = int(y + 98)
d.legend(262, 14, areas=(0,))
print(d.save("cls-d1"), d.h)
