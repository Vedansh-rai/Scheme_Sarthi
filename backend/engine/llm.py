"""
Groq LLaMA Integration for Natural Language Response Generation.
Generates conversational, human-friendly responses in user's preferred language.
"""

import os
import json
from typing import Optional

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("⚠️ Groq package not installed. Using template-based responses.")


class LLMResponseGenerator:
    """Generate natural language responses using Groq LLaMA."""

    MODEL = "llama-3.3-70b-versatile"
    FALLBACK_MODEL = "llama-3.1-8b-instant"

    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY", "")
        self.client = None
        if GROQ_AVAILABLE and self.api_key:
            self.client = Groq(api_key=self.api_key)

    @property
    def is_available(self) -> bool:
        return self.client is not None

    def generate_scheme_summary(
        self, scheme: dict, profile: dict, score_data: dict, language: str = "en"
    ) -> str:
        """Generate a personalized scheme summary in user's language."""
        if not self.is_available:
            return self._template_scheme_summary(scheme, profile, score_data, language)

        lang_instruction = "Respond in Hindi (Devanagari script)." if language == "hi" else "Respond in simple English."

        prompt = f"""You are a helpful government scheme advisor. {lang_instruction}

Explain this scheme to a user in simple, friendly language:

Scheme: {scheme['name']}
Description: {scheme['description']}
Benefits: {scheme['benefits']}

User Profile:
- Age: {profile.get('age', 'N/A')}
- Occupation: {profile.get('occupation', 'N/A')}
- Income: ₹{profile.get('income', 'N/A')}
- Category: {profile.get('category', 'N/A')}
- State: {profile.get('state', 'N/A')}

Eligibility Score: {score_data.get('percentage', 0)}%
Reasons for eligibility: {', '.join(score_data.get('reasons', []))}

Briefly explain:
1. What this scheme is about (2 lines)
2. Why this user qualifies (2-3 bullet points)
3. Key benefits they'll receive
4. How to apply (brief steps)

Keep it conversational and encouraging. Do not use complex legal language."""

        return self._call_llm(prompt)

    def generate_document_guidance(
        self, scheme: dict, profile: dict, language: str = "en"
    ) -> str:
        """Generate personalized document preparation guidance."""
        if not self.is_available:
            return self._template_document_guidance(scheme, profile, language)

        lang_instruction = "Respond in Hindi (Devanagari script)." if language == "hi" else "Respond in simple English."
        docs = scheme.get("documents_required", [])

        prompt = f"""You are a helpful government scheme advisor. {lang_instruction}

Help this user prepare documents for:
Scheme: {scheme['name']}

Required Documents: {json.dumps(docs)}

User Profile:
- Category: {profile.get('category', 'General')}
- State: {profile.get('state', 'N/A')}
- Occupation: {profile.get('occupation', 'N/A')}

For each document:
1. Explain what it is and where to get it
2. Any tips for the user's specific situation
3. Common mistakes to avoid
4. Where to get it (office/online)

Be practical and helpful. Use bullet points."""

        return self._call_llm(prompt)

    def generate_form_assistance(
        self, scheme: dict, profile: dict, language: str = "en"
    ) -> str:
        """Generate form-filling guidance with pre-filled suggestions."""
        if not self.is_available:
            return self._template_form_assistance(scheme, profile, language)

        lang_instruction = "Respond in Hindi (Devanagari script)." if language == "hi" else "Respond in simple English."
        form_fields = scheme.get("form_fields", [])

        prompt = f"""You are a helpful government scheme advisor. {lang_instruction}

Help this user fill the application form for:
Scheme: {scheme['name']}
Application URL: {scheme.get('application_url', 'N/A')}

Form Fields: {json.dumps(form_fields)}

User Profile:
{json.dumps(profile, indent=2)}

For each form field:
1. Explain what to fill
2. Suggest the value based on user's profile
3. Highlight the common mistake mentioned
4. Give any additional tips

Be friendly and clear. Use a numbered list format."""

        return self._call_llm(prompt)

    def generate_chat_response(
        self, user_message: str, context: dict, language: str = "en"
    ) -> str:
        """Generate a conversational response for the chat interface."""
        if not self.is_available:
            return self._template_chat_response(user_message, context, language)

        lang_instruction = "Respond in Hindi (Devanagari script)." if language == "hi" else "Respond in simple English."

        prompt = f"""You are a friendly Government Scheme Advisor chatbot. {lang_instruction}

Current context: {json.dumps(context)}
User message: {user_message}

Respond helpfully and conversationally. If asking a profiling question, be warm and explain why you need the information. Keep responses concise (2-4 sentences max)."""

        return self._call_llm(prompt)

    def _call_llm(self, prompt: str) -> str:
        """Make API call to Groq LLaMA."""
        try:
            response = self.client.chat.completions.create(
                model=self.MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful Indian Government Scheme Advisor."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1024,
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"⚠️ LLM API error: {e}")
            # Try fallback model
            try:
                response = self.client.chat.completions.create(
                    model=self.FALLBACK_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a helpful Indian Government Scheme Advisor."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=1024,
                    temperature=0.7,
                )
                return response.choices[0].message.content
            except Exception as e2:
                print(f"⚠️ Fallback LLM also failed: {e2}")
                return "I'm having trouble generating a response right now. Please try again."

    # --- Template-based fallbacks (no LLM needed) ---

    def _template_scheme_summary(self, scheme: dict, profile: dict, score_data: dict, language: str) -> str:
        if language == "hi":
            name = scheme.get("name_hi", scheme["name"])
            desc = scheme.get("description_hi", scheme["description"])
            benefits = scheme.get("benefits_hi", scheme["benefits"])
            return (
                f"📋 **{name}**\n\n"
                f"{desc}\n\n"
                f"✅ **आप क्यों पात्र हैं** (स्कोर: {score_data.get('percentage', 0)}%):\n"
                + "\n".join(f"• {r}" for r in score_data.get("reasons", []))
                + f"\n\n💰 **लाभ:** {benefits}\n\n"
                f"🔗 **आवेदन:** {scheme.get('application_url', 'N/A')}"
            )
        else:
            return (
                f"📋 **{scheme['name']}**\n\n"
                f"{scheme['description']}\n\n"
                f"✅ **Why you're eligible** (Score: {score_data.get('percentage', 0)}%):\n"
                + "\n".join(f"• {r}" for r in score_data.get("reasons", []))
                + f"\n\n💰 **Benefits:** {scheme['benefits']}\n\n"
                f"🔗 **Apply:** {scheme.get('application_url', 'N/A')}"
            )

    def _template_document_guidance(self, scheme: dict, profile: dict, language: str) -> str:
        docs_key = "documents_required_hi" if language == "hi" else "documents_required"
        docs = scheme.get(docs_key, scheme.get("documents_required", []))
        header = "📄 आवश्यक दस्तावेज:" if language == "hi" else "📄 Required Documents:"
        items = "\n".join(f"  {i+1}. {doc}" for i, doc in enumerate(docs))
        return f"{header}\n{items}"

    def _template_form_assistance(self, scheme: dict, profile: dict, language: str) -> str:
        fields = scheme.get("form_fields", [])
        if not fields:
            return "Form field information not available for this scheme."

        lines = []
        header = "📝 फॉर्म भरने की सहायता:" if language == "hi" else "📝 Form Filling Guide:"
        lines.append(header)
        for i, field in enumerate(fields, 1):
            lines.append(f"\n**{i}. {field['field']}**")
            lines.append(f"   💡 Hint: {field['hint']}")
            lines.append(f"   ⚠️ Common mistake: {field['common_mistake']}")
            # Auto-suggest from profile
            suggestion = self._suggest_field_value(field["field"], profile)
            if suggestion:
                lines.append(f"   ✨ Suggested value: {suggestion}")

        return "\n".join(lines)

    def _suggest_field_value(self, field_name: str, profile: dict) -> Optional[str]:
        """Suggest form field values from user profile."""
        field_lower = field_name.lower()
        if "name" in field_lower:
            return profile.get("name", "")
        elif "age" in field_lower or "dob" in field_lower:
            return f"Age: {profile.get('age', 'N/A')}"
        elif "income" in field_lower:
            return f"₹{profile.get('income', 'N/A')}"
        elif "category" in field_lower or "caste" in field_lower:
            return profile.get("category", "").upper()
        elif "occupation" in field_lower:
            return profile.get("occupation", "")
        elif "state" in field_lower:
            return profile.get("state", "")
        elif "district" in field_lower:
            return profile.get("district", "")
        return None

    def _template_chat_response(self, user_message: str, context: dict, language: str) -> str:
        """Simple template response when LLM is unavailable."""
        step = context.get("step", "greeting")
        if language == "hi":
            return "कृपया अपनी जानकारी दें ताकि मैं आपकी मदद कर सकूं।"
        return "Please provide your information so I can help you find eligible schemes."
