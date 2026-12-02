class Activitylog:
    VALIDCATEGORIES = ["Art","Music","Play","Sensory","Motor","PE"]
    def __init__(self):
        self.Activities = {}
    def Addactivity(self, date, name, category):
        if category not in self.VALIDCATEGORIES:
            raise ValueError(f"Invalid category: {category}")
        self.Activities.setdefault(date, {})
        self.Activities[date][name] = {"category": category, "completed": False, "photos": []}
    def Addphoto(self, date, name, photo_path):
        self.Activities.setdefault(date, {})
        self.Activities[date][name]["photos"].append(photo_path)
    def Setstatus(self, date, name, completed):
        self.Activities.setdefault(date, {})
        self.Activities[date][name]["completed"] = bool(completed)
class Bookletlog:
    def __init__(self):
        self.Booklets = {}
    def Addbooklet(self, date, booklet_type, pages=1, completed=False):
        self.Booklets.setdefault(date, []).append({"type": booklet_type, "pages": int(pages), "completed": bool(completed)})
    def Setstatus(self, date, booklet_type, completed):
        for entry in self.Booklets.get(date, []):
            if entry["type"] == booklet_type:
                entry["completed"] = bool(completed)

class Monthlyhighlightslog:
    def __init__(self):
        self.Highlights = {}
    def Addhighlight(self, month_key, item, notes=""):
        self.Highlights.setdefault(month_key, []).append({"item": item, "notes": notes})

class Circletimelog:
    VALIDREASONS = ["Did not participate", "Tired", "Shy", "Absent"]
    def __init__(self):
        self.Sessions = {}
    def Addsession(self, Date, Topic, Subject="General", Participated=True, Reason=None, Notes="", Teachernotes="", Pronunciation_issues=None):
        Cleanreason = None if Participated else (Reason if Reason in self.VALIDREASONS else "Did not participate")
        self.Sessions.setdefault(Date, []).append({"Subject": Subject, "Topic": Topic, "Participated": bool(Participated), "Reason": Cleanreason, "Notes": Notes, "Teachernotes": [Teachernotes] if Teachernotes else [], "Pronunciation_issues": dict(Pronunciation_issues) if Pronunciation_issues else {}})
class Meallog:
    def __init__(self):
        self.Bottlecolors = []
        self.Lunchboxcolors = []
        self.Meals = {}
    def Setitemsinfo(self, Bottlecolors=None, Lunchboxcolor=None, Bottlecolor=None):
        if Bottlecolors is not None:
            self.Bottlecolors = [c.strip() for c in Bottlecolors if c.strip()]
        elif Bottlecolor is not None and str(Bottlecolor).strip():
            self.Bottlecolors = [c.strip() for c in str(Bottlecolor).split(",") if c.strip()]
        if Lunchboxcolor is not None:
            if isinstance(Lunchboxcolor, list):
                self.Lunchboxcolors = [c.strip() for c in Lunchboxcolor if c.strip()]
            elif str(Lunchboxcolor).strip():
                self.Lunchboxcolors = [c.strip() for c in str(Lunchboxcolor).split(",") if c.strip()]
    def Addmealentry(self, date, period, source, food_name, status):
        self.Meals.setdefault(date, []).append({"period": period, "source": source, "food": food_name, "status": status})



PARENT_FOOD_NOTE = "Note: No sweets or fruits are served during breakfast; they are served in snacks after lunch."

class Dailyreport:
    def __init__(self, Activity_log, Booklet_log, Circle_log, Meal_log, Monthly_log=None):
        self.Activity_log = Activity_log
        self.Booklet_log = Booklet_log
        self.Circle_log = Circle_log
        self.Meal_log = Meal_log
        self.Monthly_log = Monthly_log if Monthly_log is not None else Monthlyhighlightslog()

    def Showbydate(self, date):
        month_key = date[:7]
        print(f"=== Daily Report: {date} ===")

        print("\n[Activities]")
        acts = self.Activity_log.Activities.get(date, {})
        if not acts:
            print("No activities recorded.")
        for name, info in acts.items():
            status = "Completed" if info["completed"] else "In progress"
            print(f"- {name} ({info['category']}): {status}")
            for ph in info.get("photos", []):
                print(f"  Media: {ph}")

        print("\n[Booklets]")
        books = self.Booklet_log.Booklets.get(date, [])
        if not books:
            print("No booklets recorded.")
        for info in books:
            status = "Completed" if info["completed"] else "In progress"
            print(f"- Type: {info['type']} | Pages solved: {info['pages']} ({status})")

        print("\n[Circle Time]")
        sessions = self.Circle_log.Sessions.get(date, [])
        if not sessions:
            print("No circle time sessions recorded.")
        for s in sessions:
            part = "Yes" if s["Participated"] else f"No ({s['Reason']})"
            print(f"- [{s.get('Subject', 'General')}] Topic: {s['Topic']} | Participated: {part}")
            if s["Notes"]:
                print(f"  Notes: {s['Notes']}")
            if s["Teachernotes"]:
                print(f"  Teacher notes: {', '.join(s['Teachernotes'])}")
            if s["Pronunciation_issues"]:
                print(f"  Pronunciation issues: {s['Pronunciation_issues']}")

        print("\n[Meals & Items]")
        bottles = ", ".join(self.Meal_log.Bottlecolors) if self.Meal_log.Bottlecolors else "-"
        lunchboxes = ", ".join(self.Meal_log.Lunchboxcolors) if self.Meal_log.Lunchboxcolors else "-"
        print(f"- Bottles: {bottles} | Lunchboxes: {lunchboxes}")
        day_meals = self.Meal_log.Meals.get(date, [])
        if not day_meals:
            print("No meals recorded for this date.")
        for m in day_meals:
            src_label = "Home (Lunchbox)" if m["source"] == "Home" else "Nursery"
            print(f"- [{m['period']}] ({src_label}) {m['food']} -> {m['status']}")
        print(f"- {PARENT_FOOD_NOTE}")

        print(f"\n[New This Month - {month_key}]")
        highlights = self.Monthly_log.Highlights.get(month_key, [])
        if not highlights:
            print("No new monthly items recorded.")
        for h in highlights:
            line = f"- {h['item']}"
            if h.get("notes"):
                line += f" ({h['notes']})"
            print(line)

class ChildRegistry:
    def __init__(self):
        self.Children = {}
    def Addchild(self, child_id, name, group_name="", bottle_colors=None, lunchbox_colors=None):
        self.Children[child_id] = {
            "name": name,
            "group": group_name,
            "bottle_colors": list(bottle_colors or []),
            "lunchbox_colors": list(lunchbox_colors or []),
        }
