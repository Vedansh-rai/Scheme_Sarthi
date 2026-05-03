"""
User Profiling Engine.
Manages conversational flow for collecting user information.
"""

from typing import Optional


# Profiling questions in order
PROFILE_QUESTIONS = [
    {
        "id": "language",
        "question_en": "Welcome! 🙏 Which language do you prefer?\nकृपया अपनी भाषा चुनें।",
        "question_hi": "स्वागत है! 🙏 कृपया अपनी भाषा चुनें।",
        "type": "choice",
        "options": [
            {"value": "en", "label_en": "English", "label_hi": "English"},
            {"value": "hi", "label_en": "हिंदी", "label_hi": "हिंदी"}
        ],
        "field": "language",
        "required": True
    },
    {
        "id": "name",
        "question_en": "What is your name?",
        "question_hi": "आपका नाम क्या है?",
        "type": "text",
        "field": "name",
        "required": True,
        "placeholder_en": "Enter your full name",
        "placeholder_hi": "अपना पूरा नाम दर्ज करें"
    },
    {
        "id": "age",
        "question_en": "How old are you?",
        "question_hi": "आपकी उम्र क्या है?",
        "type": "number",
        "field": "age",
        "required": True,
        "min": 1,
        "max": 120,
        "placeholder_en": "Enter your age",
        "placeholder_hi": "अपनी उम्र दर्ज करें"
    },
    {
        "id": "gender",
        "question_en": "What is your gender?",
        "question_hi": "आपका लिंग क्या है?",
        "type": "choice",
        "options": [
            {"value": "male", "label_en": "Male", "label_hi": "पुरुष"},
            {"value": "female", "label_en": "Female", "label_hi": "महिला"},
            {"value": "other", "label_en": "Other", "label_hi": "अन्य"}
        ],
        "field": "gender",
        "required": True
    },
    {
        "id": "state",
        "question_en": "Which state do you live in?",
        "question_hi": "आप किस राज्य में रहते हैं?",
        "type": "select",
        "options": [
            {"value": s, "label_en": s, "label_hi": s} for s in [
                "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
                "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh",
                "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
                "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
                "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
                "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
                "West Bengal", "Delhi", "Jammu and Kashmir", "Ladakh",
                "Chandigarh", "Puducherry", "Andaman and Nicobar Islands",
                "Dadra and Nagar Haveli and Daman and Diu", "Lakshadweep"
            ]
        ],
        "field": "state",
        "required": True
    },
    {
        "id": "district",
        "question_en": "Which district?",
        "question_hi": "कौन सा जिला?",
        "type": "text",
        "field": "district",
        "required": False,
        "placeholder_en": "Enter your district name",
        "placeholder_hi": "अपने जिले का नाम दर्ज करें"
    },
    {
        "id": "area",
        "question_en": "Do you live in a rural or urban area?",
        "question_hi": "आप ग्रामीण या शहरी क्षेत्र में रहते हैं?",
        "type": "choice",
        "options": [
            {"value": "rural", "label_en": "Rural (Village)", "label_hi": "ग्रामीण (गांव)"},
            {"value": "urban", "label_en": "Urban (City/Town)", "label_hi": "शहरी (शहर)"}
        ],
        "field": "area",
        "required": True
    },
    {
        "id": "occupation",
        "question_en": "What is your occupation?",
        "question_hi": "आपका पेशा क्या है?",
        "type": "choice",
        "options": [
            {"value": "farmer", "label_en": "Farmer", "label_hi": "किसान"},
            {"value": "student", "label_en": "Student", "label_hi": "छात्र"},
            {"value": "salaried", "label_en": "Salaried Employee", "label_hi": "वेतनभोगी कर्मचारी"},
            {"value": "self_employed", "label_en": "Self-Employed", "label_hi": "स्व-रोजगार"},
            {"value": "business", "label_en": "Business Owner", "label_hi": "व्यापारी"},
            {"value": "laborer", "label_en": "Daily Wage Laborer", "label_hi": "दैनिक मजदूर"},
            {"value": "unemployed", "label_en": "Unemployed", "label_hi": "बेरोजगार"}
        ],
        "field": "occupation",
        "required": True
    },
    {
        "id": "income",
        "question_en": "What is your annual family income (in ₹)?",
        "question_hi": "आपकी वार्षिक पारिवारिक आय कितनी है (₹ में)?",
        "type": "choice",
        "options": [
            {"value": 50000, "label_en": "Below ₹50,000", "label_hi": "₹50,000 से कम"},
            {"value": 100000, "label_en": "₹50,000 - ₹1,00,000", "label_hi": "₹50,000 - ₹1,00,000"},
            {"value": 200000, "label_en": "₹1,00,000 - ₹2,00,000", "label_hi": "₹1,00,000 - ₹2,00,000"},
            {"value": 300000, "label_en": "₹2,00,000 - ₹3,00,000", "label_hi": "₹2,00,000 - ₹3,00,000"},
            {"value": 500000, "label_en": "₹3,00,000 - ₹5,00,000", "label_hi": "₹3,00,000 - ₹5,00,000"},
            {"value": 800000, "label_en": "₹5,00,000 - ₹8,00,000", "label_hi": "₹5,00,000 - ₹8,00,000"},
            {"value": 1200000, "label_en": "₹8,00,000 - ₹12,00,000", "label_hi": "₹8,00,000 - ₹12,00,000"},
            {"value": 2000000, "label_en": "Above ₹12,00,000", "label_hi": "₹12,00,000 से ऊपर"}
        ],
        "field": "income",
        "required": True
    },
    {
        "id": "education",
        "question_en": "What is your highest education level?",
        "question_hi": "आपकी उच्चतम शिक्षा का स्तर क्या है?",
        "type": "choice",
        "options": [
            {"value": "none", "label_en": "No formal education", "label_hi": "कोई औपचारिक शिक्षा नहीं"},
            {"value": "below_8th", "label_en": "Below 8th Class", "label_hi": "8वीं कक्षा से नीचे"},
            {"value": "8th_pass", "label_en": "8th Pass", "label_hi": "8वीं पास"},
            {"value": "10th_pass", "label_en": "10th Pass", "label_hi": "10वीं पास"},
            {"value": "12th_pass", "label_en": "12th Pass", "label_hi": "12वीं पास"},
            {"value": "graduate", "label_en": "Graduate", "label_hi": "स्नातक"},
            {"value": "post_graduate", "label_en": "Post Graduate", "label_hi": "स्नातकोत्तर"},
            {"value": "phd", "label_en": "PhD / Doctorate", "label_hi": "पीएचडी / डॉक्टरेट"}
        ],
        "field": "education",
        "required": True
    },
    {
        "id": "category",
        "question_en": "What is your social category?",
        "question_hi": "आपकी सामाजिक श्रेणी क्या है?",
        "type": "choice",
        "options": [
            {"value": "general", "label_en": "General", "label_hi": "सामान्य"},
            {"value": "obc", "label_en": "OBC (Other Backward Class)", "label_hi": "OBC (अन्य पिछड़ा वर्ग)"},
            {"value": "sc", "label_en": "SC (Scheduled Caste)", "label_hi": "SC (अनुसूचित जाति)"},
            {"value": "st", "label_en": "ST (Scheduled Tribe)", "label_hi": "ST (अनुसूचित जनजाति)"}
        ],
        "field": "category",
        "required": True
    },
    {
        "id": "disability",
        "question_en": "Do you have any disability?",
        "question_hi": "क्या आपको कोई विकलांगता है?",
        "type": "choice",
        "options": [
            {"value": "none", "label_en": "No", "label_hi": "नहीं"},
            {"value": "physical", "label_en": "Physical Disability", "label_hi": "शारीरिक विकलांगता"},
            {"value": "visual", "label_en": "Visual Impairment", "label_hi": "दृष्टि दोष"},
            {"value": "hearing", "label_en": "Hearing Impairment", "label_hi": "श्रवण दोष"},
            {"value": "intellectual", "label_en": "Intellectual Disability", "label_hi": "बौद्धिक विकलांगता"},
            {"value": "other", "label_en": "Other", "label_hi": "अन्य"}
        ],
        "field": "disability",
        "required": True
    },
    {
        "id": "special_conditions",
        "question_en": "Do any of these apply to you? (Select all that apply, or skip)",
        "question_hi": "क्या इनमें से कोई आप पर लागू होता है? (सभी लागू चुनें, या छोड़ दें)",
        "type": "multi_choice",
        "options": [
            {"value": "widow", "label_en": "Widow", "label_hi": "विधवा"},
            {"value": "ex_serviceman", "label_en": "Ex-Serviceman", "label_hi": "भूतपूर्व सैनिक"},
            {"value": "bpl", "label_en": "Below Poverty Line (BPL)", "label_hi": "गरीबी रेखा से नीचे (BPL)"},
            {"value": "senior_citizen", "label_en": "Senior Citizen (60+)", "label_hi": "वरिष्ठ नागरिक (60+)"},
            {"value": "pregnant", "label_en": "Pregnant / Lactating Mother", "label_hi": "गर्भवती / स्तनपान कराने वाली माता"},
            {"value": "girl_child", "label_en": "Have Girl Child (under 10)", "label_hi": "बालिका है (10 वर्ष से कम)"},
            {"value": "artisan", "label_en": "Traditional Artisan / Craftsperson", "label_hi": "पारंपरिक कारीगर / शिल्पकार"},
            {"value": "none", "label_en": "None of the above", "label_hi": "इनमें से कोई नहीं"}
        ],
        "field": "special_conditions",
        "required": False
    }
]


class UserProfiler:
    """Manages the conversational profiling flow."""

    def __init__(self):
        self.questions = PROFILE_QUESTIONS

    @property
    def total_steps(self) -> int:
        """Total number of profiling steps."""
        return len(self.questions)

    def get_question(self, step: int, language: str = "en") -> Optional[dict]:
        """Get the question for a given step."""
        if step < 0 or step >= len(self.questions):
            return None

        q = self.questions[step]
        lang_key = "hi" if language == "hi" else "en"

        result = {
            "id": q["id"],
            "question": q.get(f"question_{lang_key}", q.get("question_en")),
            "type": q["type"],
            "field": q["field"],
            "required": q.get("required", False),
            "step": step,
            "total_steps": len(self.questions),
            "progress": round((step / len(self.questions)) * 100),
        }

        if "placeholder_en" in q:
            result["placeholder"] = q.get(f"placeholder_{lang_key}", q.get("placeholder_en"))

        if "options" in q:
            result["options"] = [
                {
                    "value": o["value"],
                    "label": o.get(f"label_{lang_key}", o.get("label_en"))
                }
                for o in q["options"]
            ]

        if "min" in q:
            result["min"] = q["min"]
        if "max" in q:
            result["max"] = q["max"]

        return result

    def validate_answer(self, step: int, answer) -> dict:
        """Validate user's answer for a given step."""
        if step < 0 or step >= len(self.questions):
            return {"valid": False, "error": "Invalid step"}

        q = self.questions[step]

        # Required check
        if q.get("required") and (answer is None or answer == "" or answer == []):
            return {"valid": False, "error": "This field is required"}

        # Type-specific validation
        if q["type"] == "number":
            try:
                val = int(answer)
                if "min" in q and val < q["min"]:
                    return {"valid": False, "error": f"Must be at least {q['min']}"}
                if "max" in q and val > q["max"]:
                    return {"valid": False, "error": f"Must be at most {q['max']}"}
                return {"valid": True, "value": val}
            except (ValueError, TypeError):
                return {"valid": False, "error": "Please enter a valid number"}

        if q["type"] == "choice":
            valid_values = [str(o["value"]) for o in q.get("options", [])]
            if str(answer) not in valid_values:
                return {"valid": False, "error": "Please select a valid option"}
            # Return the correct type
            for o in q.get("options", []):
                if str(o["value"]) == str(answer):
                    return {"valid": True, "value": o["value"]}

        if q["type"] == "select":
            valid_values = [o["value"] for o in q.get("options", [])]
            if answer not in valid_values:
                return {"valid": False, "error": "Please select a valid option"}
            return {"valid": True, "value": answer}

        if q["type"] == "multi_choice":
            if isinstance(answer, list):
                return {"valid": True, "value": [a for a in answer if a != "none"]}
            return {"valid": True, "value": [answer] if answer and answer != "none" else []}

        if q["type"] == "text":
            if isinstance(answer, str) and len(answer.strip()) > 0:
                return {"valid": True, "value": answer.strip()}
            if q.get("required"):
                return {"valid": False, "error": "Please enter a value"}
            return {"valid": True, "value": answer}

        return {"valid": True, "value": answer}

    def build_profile(self, answers: dict) -> dict:
        """Build a structured profile from collected answers."""
        profile = {}
        for q in self.questions:
            field = q["field"]
            if field in answers:
                profile[field] = answers[field]

        return profile

    @property
    def total_steps(self) -> int:
        return len(self.questions)
