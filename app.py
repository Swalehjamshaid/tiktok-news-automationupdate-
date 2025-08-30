import streamlit as st
import feedparser
from transformers import pipeline
import requests
import json
import os
import time

# --- Firebase Imports ---
import firebase_admin
from firebase_admin import credentials, firestore

# --- Check for Firebase credentials and initialize app ---
# This part is crucial for the app to work in a real-world environment.
try:
    firebase_config = json.loads(os.environ.get('FIREBASE_CONFIG'))
    if not firebase_admin._apps:
        cred = credentials.Certificate(firebase_config)
        firebase_admin.initialize_app(cred)
    db = firestore.client()
except Exception as e:
    st.error(f"Error initializing Firebase: {e}")
    st.info("The app will run in a limited, non-persistent mode. Please set up Firebase for full functionality.")
    db = None

# --- Function Definitions ---

@st.cache_resource
def get_summarizer_pipeline():
    """Initializes and caches the summarization pipeline."""
    return pipeline("summarization")

@st.cache_resource
def get_translator_pipeline():
    """Initializes and caches the translation pipeline."""
    # Using a general-purpose model for translation
    return pipeline("translation_en_to_hi")

def fetch_rss_feed(url):
    """Fetches and parses an RSS feed."""
    return feedparser.parse(url)

def summarize_text(text):
    """Summarizes text using the pre-trained model."""
    summarizer = get_summarizer_pipeline()
    # The summarizer may not handle long texts, so we truncate
    max_length = 130
    min_length = 30
    try:
        summary = summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        st.warning(f"Summarization failed: {e}. Returning original text.")
        return text

def translate_text(text):
    """Translates text from English to Hindi."""
    translator = get_translator_pipeline()
    try:
        translation = translator(text, max_length=150)
        return translation[0]['translation_text']
    except Exception as e:
        st.warning(f"Translation failed: {e}. Returning original text.")
        return text

def post_to_tiktok(video_url, title, access_token):
    """Placeholder function for posting to TikTok API."""
    # The TikTok API endpoint URL
    url = "https://open-api.tiktok.com/v1/video/upload/"
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    data = {
        "upload_type": "pull_from_url",
        "video_url": video_url,
        "privacy_level": "PUBLIC",
        "title": title
    }

    try:
        response = requests.post(url, headers=headers, data=json.dumps(data))
        response.raise_for_status()  # Raise an exception for bad status codes
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"TikTok API request failed: {e}")
        return {"error": str(e)}

# --- Streamlit UI ---
st.title("Automated News Video Creator")
st.markdown("This service fetches news, summarizes it, and prepares it for TikTok.")

# User inputs
rss_url = st.text_input("Enter RSS Feed URL:", "http://rss.cnn.com/rss/cnn_topstories.rss")
access_token = st.text_input("Enter your TikTok Access Token:")

if st.button("Generate & Post News Video"):
    if not rss_url or not access_token:
        st.warning("Please enter both the RSS Feed URL and the TikTok Access Token.")
    else:
        with st.spinner("Processing news and preparing video..."):
            try:
                # 1. Fetch RSS Feed
                feed = fetch_rss_feed(rss_url)
                if not feed.entries:
                    st.error("No news articles found in the RSS feed.")
                else:
                    first_article = feed.entries[0]
                    news_title = first_article.title
                    news_summary_text = first_article.summary

                    st.info(f"**Original Article Title:** {news_title}")
                    st.info(f"**Original Article Summary:** {news_summary_text}")

                    # 2. Summarize the text
                    st.write("Summarizing content...")
                    summarized_text = summarize_text(news_summary_text)
                    st.success(f"**Summarized Text:** {summarized_text}")

                    # 3. Translate the text
                    st.write("Translating to Hindi...")
                    translated_text = translate_text(summarized_text)
                    st.success(f"**Translated Text (Hindi):** {translated_text}")

                    # 4. (Placeholder for Video Generation)
                    # In a real app, you would use a service like Cloudinary or a Python library to create a video
                    # with the translated text as subtitles.
                    st.info("Video generation simulated. Proceeding to post...")
                    
                    # 5. Post to TikTok
                    # A dummy video URL is used here for demonstration
                    dummy_video_url = "https://example.com/dummy_video.mp4"
                    response = post_to_tiktok(dummy_video_url, news_title, access_token)

                    if 'data' in response and response['data']['video_id']:
                        st.success("🎉 Video posted successfully to TikTok!")
                        st.json(response)
                    else:
                        st.error("Failed to post video to TikTok.")
                        st.json(response)

            except Exception as e:
                st.error(f"An error occurred: {e}")
