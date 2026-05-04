"""
Groq LLaMA Integration for Natural Language Response Generation.
Generates conversational, human-friendly responses in user's preferred language.
Includes web search fallback for real-time information.
"""

import json
import logging
import os
from typing import Optional

from engine.web_search import search_government_schemes, format_web_results_for_llm

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False

logger = logging.getLogger(__name__)

if not GROQ_AVAILABLE:
    logger.warning("Groq package not installed. Using template-based responses.")


class LLMResponseGenerator:
    """Generate natural language responses using Groq LLaMA."""

    MODEL = "llama-3.3-70b-versatile"
    FALLBACK_MODEL = "llama-3.1-8b-instant"
    REQUEST_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "20"))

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
        self, user_message: str, context: dict, language: str = "en",
        profile: dict = None, history: list = None,
        web_context: str = "",
    ) -> str:
        """Generate a conversational response for the chat interface."""
        if not self.is_available:
            return self._template_chat_response(user_message, context, language)

        lang_instruction = "Respond in Hindi (Devanagari script)." if language == "hi" else "Respond in simple English."

        # Build profile context so the LLM never re-asks known info
        profile_section = ""
        if profile and any(v for v in profile.values() if v):
            profile_section = f"""\n\nYou already know the following about this user (DO NOT ask for any of this again):
- Name: {profile.get('name', 'N/A')}
- Age: {profile.get('age', 'N/A')}
- Gender: {profile.get('gender', 'N/A')}
- State: {profile.get('state', 'N/A')}
- Occupation: {profile.get('occupation', 'N/A')}
- Annual Income: ₹{profile.get('income', 'N/A')}
- Education: {profile.get('education', 'N/A')}
- Category: {profile.get('category', 'N/A')}
- Area: {profile.get('area', 'N/A')}
"""

        # Build conversation history for context
        history_section = ""
        if history:
            recent = history[-6:]  # Last 6 messages for context
            history_lines = []
            for h in recent:
                role = "User" if h.get("role") == "user" else "You"
                history_lines.append(f"{role}: {h.get('text', '')[:200]}")
            history_section = f"\n\nRecent conversation:\n" + "\n".join(history_lines)

        # Web search context (fallback for real-time info)
        web_section = f"\n\n{web_context}" if web_context else ""

        prompt = f"""You are SchemeSarthi, a friendly and knowledgeable Government Scheme Advisor chatbot. {lang_instruction}
{profile_section}{history_section}{web_section}

IMPORTANT RULES:
- NEVER ask the user for information you already have in their profile above (state, age, gender, occupation, etc.)
- Use their profile data to give personalized, specific answers immediately
- If they ask about a scheme, give them direct information relevant to their profile
- Keep responses concise (3-5 sentences), helpful, and actionable
- Reference specific schemes from your knowledge when possible
- If web search results are provided, use them to supplement your answer with the latest information

User message: {user_message}

Respond directly and helpfully."""

        return self._call_llm(prompt)

    def _call_llm(self, prompt: str) -> str:
        """Make API call to Groq LLaMA with timeout + fallback model."""
        try:
            response = self.client.chat.completions.create(
                model=self.MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful Indian Government Scheme Advisor."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=1024,
                temperature=0.7,
                timeout=self.REQUEST_TIMEOUT_S,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning("LLM API error (%s); trying fallback model", e)
            try:
                response = self.client.chat.completions.create(
                    model=self.FALLBACK_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a helpful Indian Government Scheme Advisor."},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=1024,
                    temperature=0.7,
                    timeout=self.REQUEST_TIMEOUT_S,
                )
                return response.choices[0].message.content
            except Exception as e2:
                logger.error("Fallback LLM also failed: %s", e2)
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

    # --- Scheme Q&A (Ask the Agent) ---

    def generate_scheme_qa(
        self,
        question: str,
        relevant_schemes: list,
        profile: dict = None,
        language: str = "en",
        web_context: str = "",
    ) -> str:
        """Generate a comprehensive answer about government schemes/subsidies.
        Uses web_context as a fallback when local DB has limited info."""
        if not self.is_available:
            return self._template_scheme_qa(question, relevant_schemes, profile, language)

        lang_instruction = (
            "Respond in Hindi (Devanagari script)."
            if language == "hi"
            else "Respond in simple English."
        )

        # Build scheme context from our database
        scheme_context = ""
        if relevant_schemes:
            scheme_lines = []
            for s in relevant_schemes[:8]:
                name = s.get("name_hi" if language == "hi" else "name", s.get("name", ""))
                desc = s.get("description_hi" if language == "hi" else "description", s.get("description", ""))
                benefits = s.get("benefits_hi" if language == "hi" else "benefits", s.get("benefits", ""))
                eligibility = json.dumps(s.get("eligibility", {}), ensure_ascii=False)
                docs = ", ".join(s.get("documents_required", [])[:5])
                app_process = s.get("application_process", s.get("application_process_hi", "N/A"))
                app_url = s.get("application_url", "N/A")
                scheme_lines.append(
                    f"- **{name}**: {desc}\n"
                    f"  Benefits: {benefits}\n"
                    f"  Eligibility: {eligibility}\n"
                    f"  Documents: {docs}\n"
                    f"  How to apply: {app_process}\n"
                    f"  Apply URL: {app_url}"
                )
            scheme_context = "\n\n".join(scheme_lines)

        profile_context = ""
        if profile and any(v for v in profile.values() if v):
            profile_context = f"""
User Profile (use this to personalize your answer):
- Name: {profile.get('name', 'N/A')}
- Age: {profile.get('age', 'N/A')}
- Gender: {profile.get('gender', 'N/A')}
- State: {profile.get('state', 'N/A')}
- Occupation: {profile.get('occupation', 'N/A')}
- Annual Income: ₹{profile.get('income', 'N/A')}
- Education: {profile.get('education', 'N/A')}
- Category: {profile.get('category', 'N/A')}
- Disability: {profile.get('disability', 'none')}
"""

        # Web search fallback context
        web_section = ""
        if web_context:
            web_section = f"\n\n{web_context}\n\nNote: Use web results to supplement your answer with the latest, real-time information. Cite sources when using web data."

        prompt = f"""You are SchemeSarthi, an expert AI advisor on Indian Government schemes, subsidies, and welfare programs. {lang_instruction}

You have deep knowledge about all central and state government schemes in India including:
- PM Kisan, Ayushman Bharat, PM Awas Yojana, Mudra Yojana, Sukanya Samriddhi, etc.
- State-specific schemes, subsidies, pensions
- Application processes, eligibility criteria, required documents
- Recent updates and changes to schemes

{f"Here are relevant schemes from our database:{chr(10)}{scheme_context}" if scheme_context else ""}
{profile_context}{web_section}

User's Question: {question}

IMPORTANT RULES:
- NEVER ask the user for information already in their profile above (state, age, gender, occupation, etc.)
- Use their profile data to give personalized, specific answers immediately
- Give direct, actionable answers — don't ask clarifying questions unless truly necessary
- If their state is known, give state-specific application details directly
- If web search results are available, use them to provide the most up-to-date information

Provide a helpful, accurate, and comprehensive answer. Include:
1. Direct answer to the question
2. Eligibility criteria (if asking about a specific scheme)
3. Application process / how to apply
4. Required documents
5. Benefits / what they'll receive
6. Any tips or important things to note
7. Official website or portal link if known

If the user's profile is available, personalize the answer — tell them whether THEY are likely eligible and why.
If you're not sure about something, say so honestly rather than making up information.
Keep the response well-structured with bullet points and sections. Be conversational and encouraging."""

        return self._call_llm(prompt)

    def _template_scheme_qa(
        self, question: str, relevant_schemes: list, profile: dict, language: str
    ) -> str:
        """Fallback template when LLM is unavailable."""
        if not relevant_schemes:
            if language == "hi":
                return (
                    "मुझे आपके प्रश्न से संबंधित कोई योजना नहीं मिली। "
                    "कृपया अधिक विशिष्ट प्रश्न पूछें या https://www.myscheme.gov.in पर जाएं।"
                )
            return (
                "I couldn't find schemes matching your question. "
                "Please try a more specific query or visit https://www.myscheme.gov.in for a complete list."
            )

        lines = []
        if language == "hi":
            lines.append("📋 **आपके प्रश्न से संबंधित योजनाएं:**\n")
        else:
            lines.append("📋 **Schemes related to your question:**\n")

        for s in relevant_schemes[:5]:
            name = s.get("name_hi" if language == "hi" else "name", s.get("name", ""))
            desc = s.get("description_hi" if language == "hi" else "description", s.get("description", ""))
            benefits = s.get("benefits_hi" if language == "hi" else "benefits", s.get("benefits", ""))
            url = s.get("application_url", "")
            lines.append(f"**{name}**")
            lines.append(f"{desc}")
            lines.append(f"💰 {benefits}")
            if url:
                lines.append(f"🔗 {url}")
            lines.append("")

        if language == "hi":
            lines.append("\n💡 अधिक जानकारी के लिए https://www.myscheme.gov.in पर जाएं।")
        else:
            lines.append("\n💡 For more details, visit https://www.myscheme.gov.in")

        return "\n".join(lines)
