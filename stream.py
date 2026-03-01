# ==========================================================
# SMART DYNAMIC CONTENT GENERATOR (FINAL STABLE)
# ==========================================================

import streamlit as st
import google.generativeai as genai

# ==========================================================
# GEMINI API
# ==========================================================
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-2.5-flash")

# ==========================================================
# PAGE SETTINGS
# ==========================================================
st.set_page_config(page_title="Smart Dynamic Content Generator", layout="wide")
st.title("🚀 Smart Dynamic Content Generator")

# ==========================================================
# SESSION MEMORY
# ==========================================================
if "history" not in st.session_state:
    st.session_state.history = []

# ==========================================================
# HELPERS
# ==========================================================
def preset_range(length):
    return (120,180) if length=="short" else (500,700)

def word_count(text):
    return len(text.split())

def natural_end(text):
    return text.strip().endswith((".", "!", "?"))

# ---------- EMAIL BODY WORD COUNT ----------
def email_body_word_count(text):
    lines=text.split("\n")
    body=[]

    for line in lines:
        l=line.lower().strip()

        if l.startswith("dear"):
            continue
        if any(x in l for x in
               ["regards","sincerely","thank you","best regards"]):
            continue

        body.append(line)

    return word_count(" ".join(body))

# ---------- SAFE SENTENCE TRIM ----------
def trim_complete_sentence(text,max_words):

    words=text.split()
    if len(words)<=max_words:
        return text

    trimmed=" ".join(words[:max_words])

    last=max(
        trimmed.rfind("."),
        trimmed.rfind("!"),
        trimmed.rfind("?")
    )

    if last!=-1:
        return trimmed[:last+1]

    return trimmed


# ---------- ENSURE EMAIL ENDING (NEW FIX) ----------
def ensure_email_ending(text):

    lower=text.lower()

    endings=[
        "best regards",
        "regards",
        "sincerely",
        "yours faithfully"
    ]

    if any(e in lower[-200:] for e in endings):
        return text

    ending = """

Thank you for your time and consideration. I look forward to your response.

Best regards,
[Your Name]
"""

    return text.strip()+ending


# ==========================================================
# PROMPT BUILDER
# ==========================================================
def build_prompt(
    ctype,tone,min_w,max_w,
    audience,emoji,cta,format_style,
    keywords,user_prompt
):

    audience = audience if audience else "[Target Audience]"
    keywords = keywords if keywords else "[Relevant Keywords]"

    email_rules=""
    if ctype=="Email":
        email_rules=f"""
STRICT EMAIL STRUCTURE:

1. Subject line
2. Greeting
3. Opening paragraph
4. Main body paragraphs
5. Closing paragraph
6. Professional sign-off

IMPORTANT:
- ONLY BODY must be {min_w}-{max_w} words.
- Greeting & signature NOT included.
"""

    return f"""
You are an expert professional copywriter.

Create a {tone} {ctype}.

Target Audience: {audience}
Emoji Density: {emoji}
CTA Style: {cta}
Formatting Style: {format_style}

CRITICAL RULES:
- NEVER invent unknown facts.
- Use placeholders like:
  [Company Name], [Date], [Location], [Contact Information]
- NEVER break sentences midway.
- Always end with a complete sentence.
- Maintain proper paragraph spacing.
- No explanations.

{email_rules}

Include keywords naturally: {keywords}

USER REQUEST:
{user_prompt}
"""


# ==========================================================
# GENERATION ENGINE
# ==========================================================
def generate_content(prompt,temp,ctype,min_w,max_w):

    response=model.generate_content(
        prompt,
        generation_config={
            "temperature":temp,
            "max_output_tokens":3000
        }
    )

    text=response.text.strip()
    attempts=0

    while attempts<6:

        wc = email_body_word_count(text) if ctype=="Email" else word_count(text)
        finished = natural_end(text)

        if wc>=min_w and finished:
            break

        cont=model.generate_content(
f"""
Continue the SAME {ctype}.

RULES:
- Continue ONLY from last completed sentence.
- Do NOT restart.
- Do NOT repeat.
- End with a full sentence.

TEXT:
{text}
""",
            generation_config={
                "temperature":temp,
                "max_output_tokens":1500
            }
        )

        text += "\n\n" + cont.text.strip()
        attempts += 1

    # prevent sentence breakage
    text = trim_complete_sentence(text,max_w)

    # enforce email ending
    if ctype=="Email":
        text = ensure_email_ending(text)

    return text


# ==========================================================
# SIDEBAR HISTORY
# ==========================================================
st.sidebar.title("🕘 Prompt History")

for item in st.session_state.history[:8]:
    if st.sidebar.button(item["prompt"][:40]):
        st.session_state.selected=item


# ==========================================================
# UI INPUTS
# ==========================================================
col1,col2 = st.columns(2)

with col1:
    ctype = st.selectbox(
        "Content Type",
        ["Email","LinkedIn Post","Advertisement","Social Media Post"]
    )

    tone = st.selectbox(
        "Tone",
        ["professional","friendly","casual","persuasive"]
    )

    temp = st.slider("Creativity (Temperature)",0.1,1.0,0.7)
    audience = st.text_input("Target Audience")

with col2:
    mode = st.radio("Length Mode",["Preset","Custom"])

    if mode=="Preset":
        length = st.selectbox("Length",["short","long"])
        min_w,max_w = preset_range(length)
    else:
        min_w = st.number_input("Min Words",50,2000,300)
        max_w = st.number_input("Max Words",60,2500,600)

    emoji = st.selectbox(
        "Emoji Density",
        ["None","Low","Medium","High"]
    )

    cta = st.selectbox(
        "CTA Style",
        ["None","Soft CTA","Marketing CTA","Urgent CTA"]
    )

    format_style = st.selectbox(
        "Formatting Style",
        ["Paragraph","Bullet Points","Storytelling","Mixed"]
    )

keywords = st.text_input("Keywords (optional)")
user_prompt = st.text_area("Describe your content")


# ==========================================================
# GENERATE BUTTON
# ==========================================================
if st.button("✨ Generate Content"):

    if user_prompt.strip()=="":
        st.warning("Enter a prompt first.")
    else:
        with st.spinner("Generating..."):

            final_prompt = build_prompt(
                ctype,tone,min_w,max_w,
                audience,emoji,cta,format_style,
                keywords,user_prompt
            )

            output = generate_content(
                final_prompt,temp,ctype,min_w,max_w
            )

            st.session_state.history.insert(0,{
                "prompt":user_prompt,
                "output":output
            })


# ==========================================================
# OUTPUT
# ==========================================================
if st.session_state.history:
    latest = st.session_state.history[0]

    st.subheader("✅ Generated Content")
    st.write(latest["output"])