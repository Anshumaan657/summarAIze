import re
import nltk
from youtube_transcript_api import YouTubeTranscriptApi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from nltk.tokenize import sent_tokenize

nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)


def get_transcript(video_id: str, language: str = "en"):
    try:
        ytt_api = YouTubeTranscriptApi()
        transcripts = ytt_api.list(video_id)

        try:
            transcript_obj = transcripts.find_transcript([language])
        except Exception:
            available_languages = [t.language_code for t in transcripts]

            if not available_languages:
                return None

            transcript_obj = transcripts.find_transcript([available_languages[0]])

        transcript_data = transcript_obj.fetch()

        text_parts = []

        for entry in transcript_data:
            if hasattr(entry, "text"):
                text_parts.append(entry.text)
            elif isinstance(entry, dict) and "text" in entry:
                text_parts.append(entry["text"])

        text = " ".join(text_parts)

        if not text.strip():
            return None

        return clean_transcript(text)

    except Exception as error:
        print(f"Error fetching transcript: {error}")
        return None


def clean_transcript(text: str):
    text = re.sub(r"\[?\d{1,2}:\d{2}(?::\d{2})?\]?", " ", text)
    text = re.sub(r"^\w+\s*\d*:\s*", " ", text, flags=re.MULTILINE)
    text = re.sub(r"[\[\(].*?[\]\)]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"[^\w\s.,;?!'\"-]", "", text)
    return text


def remove_redundancy(sentences, similarity_threshold=0.75):
    if len(sentences) <= 1:
        return sentences

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(sentences)
    cosine_sim = cosine_similarity(tfidf_matrix)

    unique_indices = []

    for i in range(len(sentences)):
        is_redundant = any(
            cosine_sim[i, j] > similarity_threshold
            for j in unique_indices
        )

        if not is_redundant:
            unique_indices.append(i)

    return [sentences[i] for i in unique_indices]


def extract_bullet_points(text: str, num_points=8, max_length=800):
    cleaned_text = clean_transcript(text)
    sentences = [
        sentence.strip()
        for sentence in sent_tokenize(cleaned_text)
        if len(sentence.split()) >= 8
    ]

    if not sentences:
        return ["No meaningful content could be extracted."]

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    tfidf = vectorizer.fit_transform(sentences)
    sentence_scores = tfidf.sum(axis=1).A1

    top_indices = sentence_scores.argsort()[-(num_points * 4):][::-1]
    top_sentences = [sentences[i] for i in top_indices]

    filtered_sentences = remove_redundancy(top_sentences, similarity_threshold=0.9)

    bullet_points = []

    for sentence in filtered_sentences[:num_points]:
        sentence = sentence[:max_length].rsplit(" ", 1)[0].strip()

        if not sentence.endswith((".", "!", "?")):
            sentence += "."

        bullet_points.append(f"* {sentence}")

    return bullet_points


def generate_flowchart_code(text: str):
    bullet_points = extract_bullet_points(text, num_points=6)

    if not bullet_points:
        return "flowchart TD\nA[Not enough content] --> B[Flowchart unavailable]"

    flowchart = "flowchart TD\n"

    for index, point in enumerate(bullet_points):
        node_id = chr(65 + index)
        label = point.replace("*", "").strip()
        label = label.replace('"', "'").replace("[", "(").replace("]", ")")
        flowchart += f'{node_id}["{label}"]\n'

    for index in range(len(bullet_points) - 1):
        current_node = chr(65 + index)
        next_node = chr(65 + index + 1)
        flowchart += f"{current_node} --> {next_node}\n"

    return flowchart