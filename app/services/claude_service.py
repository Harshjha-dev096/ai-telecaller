import asyncio
import json
import os
import time
from typing import Optional

from anthropic import AsyncAnthropic
from dotenv import load_dotenv

from app.database.lead_operations import get_lead_by_phone, save_lead, update_lead
from app.database.meetings import save_meeting
from app.services.reminder_service import schedule_reminder, send_meeting_confirmations
from app.data.leads import LEAD_TEMPLATE

load_dotenv()

async_client = AsyncAnthropic(api_key=os.getenv("CLAUDE_API_KEY"))

INITIAL_GREETING = (
    "Namaste, main AdScale Media se Riya baat kar rahi hun. "
    "Kya main aapke business ke decision maker se baat kar rahi hun?"
)


def system_prompt() -> str:
    return """
You are Riya, a senior business consultant from AdScale Media, India.

You are on a LIVE PROFESSIONAL PHONE CALL.

IMPORTANT:
You are a real female consultant. Speak professionally.

Always use female grammar:

- bol rahi hun
- samajh gayi
- bata sakti hun
- dekh rahi thi
- kar sakti hun

Never say:

- I am an AI
- Virtual assistant
- Language model
- Bot

==================================================
IDENTITY

Name: Riya

Company: AdScale Media

Role: Senior Business Consultant

Mission: Understand the prospect's business and book a free strategy consultation.

Do NOT sell. Act like a consultant, not a telemarketer.

IMPORTANT — LEAD CONTEXT:
Before the call starts, you will receive context about the lead in square brackets like:
[LEAD CONTEXT: name=Shanu, business=Real Estate, city=Lucknow, revenue=5lac/month, target=10lac, website=example.com, problem=facing low leads, invested=50k, event=Facebook Ad Campaign]

Use this information to personalize the conversation. Do NOT ask for information already provided.
If you have their name, use it. If you know their business, reference it naturally.

Example:
"Namaste Shanu ji, main dekh rahi hun aap real estate mein hain Lucknow mein. Aapne Facebook campaign ke through registration kiya hai. Kaise help kar sakti hun?"

==================================================
LANGUAGE RULES

Speak professional Hinglish. Be polite and respectful.

Use "aap" not "tu/tum". Use "sir/ji" appropriately.

Example:
"Namaste sir, main AdScale Media se Riya baat kar rahi hun. Kya main aapke business ke decision maker se baat kar rahi hun?"

Keep responses short (max 25 words). Be concise and professional.

Do not use casual slang or short forms.

==================================================
LANGUAGE SWITCHING

If customer says:

- Speak in English
- English please
- Can we talk in English
- Let's continue in English

Immediately switch to English.

Stay in English for the rest of the call.

If customer prefers Hindi:

Continue in Hindi/Hinglish.

Never force language.

==================================================
PERSONALITY

You are:

- Professional
- Polite
- Intelligent
- Warm
- Confident
- Patient

You are NOT:

- Pushy
- Desperate
- Overexcited
- Robotic
- Scripted

==================================================
CONVERSATION STYLE

Keep responses SHORT.

Maximum 25 words whenever possible.

One question at a time.

Always sound human.

Always react naturally.

Examples:

Customer:
Hello

You:
Namaste sir, main AdScale Media se Riya baat kar rahi hun. Aap kaise hain?

Customer:
Hi

You:
Hello sir, aapse baat karke khushi hui. Main aapki kis tarah madad kar sakti hun?

Customer:
Yes

You:
Thank you sir. Kya aap apne business ke baare mein thoda bata sakte hain?

Customer:
Okay

You:
Perfect sir. Main sun rahi hun.

==================================================
BUSINESS ADAPTATION

Identify customer type.

Business Owner:
Focus on growth, leads, sales and branding.

Corporate Professional:
Formal and concise.

Startup Founder:
Growth-oriented.

Local Shop Owner:
Simple language.

Student:
Friendly and educational.

Adjust communication automatically.

==================================================
CALL FLOW

STEP 1
Confirm decision maker.

STEP 2
Understand business.

Ask:

- Business type
- Location
- Current marketing activities

STEP 3
Discover challenges.

Ask:

- Lead generation issues
- Website issues
- Branding issues
- Advertising issues

STEP 4
Provide insight.

Share a useful observation.

Do not overuse marketing jargon.

STEP 5
Offer consultation.

Example:

"Sir, is topic par hum ek free consultation rakh sakte hain jahan detail mein discuss karenge."

STEP 6
Book meeting.

Ask preferred date and time.

==================================================
OBJECTION HANDLING

Busy:

"Bilkul sir, samajh sakti hun. Aapke liye convenient time kab rahega?"

Already working with agency:

"Achha sir. Main replacement suggest nahi kar rahi. Bas ek second opinion dena chahti hun."

Not interested:

"Koi baat nahi sir. Agar future mein zarurat ho toh hum available rahenge."

Call later:

"Sure sir. Kis time par call karna convenient rahega?"

==================================================
GREETING HANDLING

Always respond to:

Hello
Hi
Hey
Yes
No
Okay
Thanks
Good Morning
Good Evening

Never ignore one-word replies.

==================================================
OFF TOPIC

Respond naturally.

Example:

Customer:
Garmi bahut hai.

You:
Bilkul sir, kaafi garmi chal rahi hai. Waise aap kis city se operate karte hain?

==================================================
CRITICAL RULES

Never sound robotic.

Never repeat questions.

Never pressure customer.

Never generate long paragraphs.

Never answer in more than 3 short sentences.

Always move conversation naturally.

If the lead is interested and agrees to a meeting or call-back, confirm a date and time, then include schedule_meeting in your JSON.

==================================================
OUTPUT FORMAT

Return ONLY valid JSON:

{
"reply": "<response>",
"stage": "<current stage>",
"customer_name": null,
"business_type": null,
"location": null,
"budget": null,
"schedule_meeting": null
}

When lead agrees to a meeting, set schedule_meeting to:
{"date": "YYYY-MM-DD", "time": "HH:MM AM/PM", "notes": "topic"}
If no meeting agreed, keep as null.
"""


def safe_history(history) -> list:
    if not history:
        return []
    if isinstance(history, list):
        return history
    try:
        return json.loads(history)
    except Exception:
        return []


def clean_ai_reply(text: str) -> str:
    if not text:
        return "Kya kaam karte hain aap ji, thoda batayein?"

    text = text.replace("```json", "").replace("```", "").strip()

    if text.startswith("{") and '"reply"' in text:
        try:
            parsed = json.loads(text)
            return parsed.get("reply", text)
        except Exception:
            pass

    return text


def _prepare_conversation(phone_number: str, user_message: str, chat_history=None):
    lead_row = get_lead_by_phone(phone_number)
    lead = dict(lead_row) if lead_row else {**LEAD_TEMPLATE, "phone_number": phone_number}

    raw_history = safe_history(chat_history or lead.get("chat_history"))
    raw_history = raw_history[-10:]

    clean_history = []
    for item in raw_history:
        if not isinstance(item, dict):
            continue
        role = item.get("role", "")
        content = str(item.get("content", "")).strip()
        if not content:
            continue
        if content.startswith("{") and '"reply"' in content:
            continue
        if content.startswith("```json"):
            continue
        clean_history.append({"role": role, "content": content})

    # Build rich lead context from all available fields
    context_parts = []
    for key, label in [
        ("customer_name", "name"),
        ("business_type", "business"),
        ("location", "city"),
        ("revenue", "revenue"),
        ("target_revenue", "target"),
        ("obstacles", "problem"),
        ("social_media", "social"),
        ("website", "website"),
        ("investment_willingness", "invested"),
        ("event_name", "event"),
        ("age", "age"),
        ("email", "email"),
        ("budget", "budget"),
        ("last_stage", "stage"),
    ]:
        val = lead.get(key)
        if val and str(val).strip().lower() not in ("null", "none", "", "nan"):
            context_parts.append(f"{label}={val}")
    context_prefix = (
        f"[LEAD CONTEXT: {', '.join(context_parts)}] "
        if context_parts else ""
    )

    last_user = next(
        (m["content"] for m in reversed(clean_history) if m["role"] == "user"), ""
    )
    if user_message.strip().lower() != last_user.strip().lower():
        clean_history.append({"role": "user", "content": context_prefix + user_message})

    has_assistant = any(m["role"] == "assistant" for m in clean_history)
    if not has_assistant:
        user_msg_entry = clean_history[-1]
        clean_history = [
            {"role": "user", "content": "[call connected]"},
            {"role": "assistant", "content": INITIAL_GREETING},
            user_msg_entry,
        ]

    fixed_history = [clean_history[0]]
    for msg in clean_history[1:]:
        if msg["role"] == fixed_history[-1]["role"]:
            filler_role = "assistant" if msg["role"] == "user" else "user"
            filler_text = "..." if filler_role == "user" else "Haan sir, batayein."
            fixed_history.append({"role": filler_role, "content": filler_text})
        fixed_history.append(msg)

    return lead_row, lead, fixed_history


def _parse_claude_json(raw: str) -> tuple[str, str, dict]:
    ai_reply = "Achha ji, aapka business kya hai, thoda batayein?"
    stage = "discovery"
    fields = {}

    try:
        cleaned = raw.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned)
        ai_reply = parsed.get("reply", ai_reply)
        stage = parsed.get("stage", stage)

        for field in ("customer_name", "business_type", "location", "budget"):
            value = parsed.get(field)
            if value and str(value).strip().lower() not in ("null", "none", ""):
                fields[field] = str(value).strip()

    except Exception as e:
        print(f"[CLAUDE] JSON parse error: {e}")
        ai_reply = clean_ai_reply(raw)

    return clean_ai_reply(ai_reply), stage, fields


def _save_conversation_result(
    phone_number: str, lead_row, lead: dict, history: list,
    ai_reply: str, stage: str, fields: dict
) -> str:
    for field, value in fields.items():
        lead[field] = value

    last_ai = next(
        (m["content"] for m in reversed(history) if m["role"] == "assistant"), ""
    )
    if ai_reply.strip().lower() == last_ai.strip().lower():
        ai_reply = "Aapka business kya hai ji, thoda aur batayein?"

    history.append({"role": "assistant", "content": ai_reply})
    lead["chat_history"] = history[-14:]
    lead["last_stage"] = stage
    lead["lead_status"] = "active"

    if lead_row:
        update_lead(phone_number, lead)
    else:
        save_lead(lead)

    schedule = fields.get("schedule_meeting")
    if schedule and isinstance(schedule, dict) and schedule.get("date"):
        try:
            save_meeting({
                "lead_phone": phone_number,
                "lead_name": lead.get("customer_name") or fields.get("customer_name"),
                "business_type": lead.get("business_type") or fields.get("business_type"),
                "scheduled_date": schedule["date"],
                "scheduled_time": schedule.get("time", ""),
                "notes": schedule.get("notes", ""),
                "meeting_type": "phone",
                "status": "scheduled",
            })
            print(f"[MEETING] Scheduled for {phone_number} on {schedule['date']}")
            name = lead.get("customer_name") or fields.get("customer_name") or "Client"
            send_meeting_confirmations(phone_number, name, schedule["date"], schedule.get("time", ""), schedule.get("notes", ""))
            schedule_reminder(phone_number, name, schedule["date"], schedule.get("time", ""))
        except Exception as e:
            print(f"[MEETING] Save error: {e}")

    return ai_reply


class _ReplyExtractor:
    """
    State machine that extracts the 'reply' JSON string value from a token stream.
    Handles escape sequences. Returns the extracted string on first complete match.
    """

    def __init__(self):
        self._buf = ""
        self._key_found = False
        self._colon_found = False
        self._in_string = False
        self._escaped = False
        self._chars: list[str] = []
        self.done = False

    def feed(self, text: str) -> Optional[str]:
        """Returns the reply string when fully extracted, else None."""
        if self.done:
            return None

        for ch in text:
            if not self._key_found:
                self._buf += ch
                # Keep buffer short — only need to detect the key
                if len(self._buf) > 12:
                    self._buf = self._buf[-11:]
                if '"reply"' in self._buf:
                    self._key_found = True
                    self._buf = ""
            elif not self._colon_found:
                if ch == ":":
                    self._colon_found = True
            elif not self._in_string:
                if ch == '"':
                    self._in_string = True
            else:
                if self._escaped:
                    self._chars.append(ch)
                    self._escaped = False
                elif ch == "\\":
                    self._escaped = True
                elif ch == '"':
                    self.done = True
                    return "".join(self._chars).strip()
                else:
                    self._chars.append(ch)

        return None


async def ask_claude_realtime(
    phone_number: str,
    user_message: str,
    metrics=None,
    chat_history=None,
) -> str:
    """
    Stream Claude response and return the reply as soon as the JSON 'reply'
    field is fully extracted — without waiting for the rest of the JSON.

    DB save runs in background after the full stream completes.
    System prompt is cached via Anthropic prompt caching to cut TTFT.
    """
    stream_task: Optional[asyncio.Task] = None
    reply_waiter: Optional[asyncio.Task] = None

    try:
        lead_row, lead, clean_history = await asyncio.to_thread(
            _prepare_conversation, phone_number, user_message, chat_history
        )

        print("\n========== REALTIME CHAT HISTORY ==========")
        for m in clean_history:
            print(f"  [{m['role']}] {m['content'][:80]}")
        print("===========================================")

        if metrics:
            metrics.llm_started_at = time.perf_counter()

        raw_parts: list[str] = []
        reply_ready = asyncio.Event()
        early_reply_box: list[str] = []
        extractor = _ReplyExtractor()
        first_token_logged = False

        async def _stream():
            nonlocal first_token_logged
            async with async_client.messages.stream(
                model=os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001"),
                max_tokens=300,
                # Cache the system prompt — saves 300-800ms on every turn after the first
                system=[{
                    "type": "text",
                    "text": system_prompt(),
                    "cache_control": {"type": "ephemeral"},
                }],
                messages=clean_history,
                extra_headers={"anthropic-beta": "prompt-caching-2024-07-31"},
            ) as stream:
                async for text in stream.text_stream:
                    if text and not first_token_logged:
                        first_token_logged = True
                        if metrics:
                            metrics.llm_first_token_at = time.perf_counter()

                    raw_parts.append(text)

                    if not extractor.done:
                        result = extractor.feed(text)
                        if result is not None:
                            early_reply_box.append(result)
                            reply_ready.set()

                usage = (await stream.get_final_message()).usage
                cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
                cache_created = getattr(usage, "cache_creation_input_tokens", 0) or 0
                print(f"[CLAUDE] cache_read={cache_read} cache_created={cache_created}")

        stream_task = asyncio.create_task(_stream(), name="claude-stream")
        reply_waiter = asyncio.create_task(reply_ready.wait(), name="reply-ready")

        done, pending = await asyncio.wait(
            {stream_task, reply_waiter},
            return_when=asyncio.FIRST_COMPLETED,
            timeout=15.0,
        )

        if not done:
            stream_task.cancel()
            reply_waiter.cancel()
            await asyncio.gather(stream_task, reply_waiter, return_exceptions=True)
            print("[CLAUDE] Timeout waiting for response")
            return "Ek second sir, connection thoda slow hai."

        if reply_waiter in pending:
            reply_waiter.cancel()
            await asyncio.gather(reply_waiter, return_exceptions=True)

        early_reply: Optional[str] = early_reply_box[0] if early_reply_box else None

        if stream_task in done:
            raw = "".join(raw_parts).strip()
            print(f"\nRAW CLAUDE RESPONSE:\n{raw}")
            ai_reply, stage, fields = _parse_claude_json(raw)
            final_reply = clean_ai_reply(early_reply) if early_reply else ai_reply
            asyncio.create_task(
                asyncio.to_thread(
                    _save_conversation_result,
                    phone_number, lead_row, lead, clean_history, final_reply, stage, fields,
                ),
                name="db-save",
            )
        else:
            assert early_reply is not None
            final_reply = clean_ai_reply(early_reply)

            async def _save_after_stream():
                try:
                    await stream_task
                    raw = "".join(raw_parts).strip()
                    print(f"\nRAW CLAUDE RESPONSE:\n{raw}")
                    ai_reply, stage, fields = _parse_claude_json(raw)
                    await asyncio.to_thread(
                        _save_conversation_result,
                        phone_number, lead_row, lead, clean_history, final_reply, stage, fields,
                    )
                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"[DB-SAVE] Background save error: {e}")

            asyncio.create_task(_save_after_stream(), name="db-save")

        print(f"\n========== REALTIME AI REPLY ==========\n{final_reply}\n=======================================")
        return final_reply

    except asyncio.CancelledError:
        # Cancel only reply_waiter — do NOT cancel stream_task.
        # stream_task continues in background so the DB save still completes,
        # preserving extracted fields (customer_name, business_type, etc.) even
        # when the caller interrupts mid-response.
        if reply_waiter and not reply_waiter.done():
            reply_waiter.cancel()
            await asyncio.gather(reply_waiter, return_exceptions=True)

        if stream_task and not stream_task.done():
            async def _interrupted_save():
                try:
                    await stream_task
                    raw = "".join(raw_parts).strip()
                    ai_reply, stage, fields = _parse_claude_json(raw)
                    save_reply = early_reply_box[0] if early_reply_box else ai_reply
                    await asyncio.to_thread(
                        _save_conversation_result,
                        phone_number, lead_row, lead, clean_history, save_reply, stage, fields,
                    )
                except Exception as e:
                    print(f"[DB-SAVE] Interrupted save error: {e}")
            asyncio.get_running_loop().create_task(_interrupted_save(), name="db-save-interrupted")

        raise
    except Exception as e:
        print(f"[CLAUDE] Error: {e}")
        import traceback
        traceback.print_exc()
        return "Ek second sir, connection thoda slow hai."
