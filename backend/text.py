# Text preparation: the same functions are used for plots and queries
import html
import re
import unicodedata

def clean_text(text) -> str:
    text = html.unescape(text)
    text = text.replace("{{'}}", "'")
    text = re.sub(r"<ref.{0,300}?\}\}", " ", text)
    text = re.sub(r"\{\{[^{}]*\}\}", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<ref|[\[\]{}]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize_text(text) -> list[str]:
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))   # é → e
    text = re.sub(r"['’]", "", text)                                  # don't → dont
    return re.findall(r"[a-z0-9]+", text)
