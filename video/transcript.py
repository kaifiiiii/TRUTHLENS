import re
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, VideoUnavailable


def extract_video_id(url: str):
    """
    Extracts the 11-character YouTube video ID from various URL formats.
    Returns None if no valid ID could be found.
    """
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"youtu\.be\/([0-9A-Za-z_-]{11})"
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def get_transcript(url: str):
    """
    Given a YouTube URL, fetches its transcript as a single combined string.

    Returns a dict:
        - success: bool
        - transcript: str (empty if failed)
        - error: str or None
        - video_id: str or None
    """
    video_id = extract_video_id(url)

    if not video_id:
        return {
            "success": False,
            "transcript": "",
            "error": "Could not extract a valid YouTube video ID from the URL provided.",
            "video_id": None
        }

    try:
        ytt_api = YouTubeTranscriptApi()
        try:
            fetched_transcript = ytt_api.fetch(video_id, languages=["en", "hi", "hi-IN"])
        except Exception:
            transcript_list_obj = ytt_api.list(video_id)
            first_available = next(iter(transcript_list_obj))
            fetched_transcript = first_available.fetch()

        # fetched_transcript is a FetchedTranscript object; each snippet has a .text attribute
        full_text = " ".join(snippet.text for snippet in fetched_transcript)

        return {
            "success": True,
            "transcript": full_text,
            "error": None,
            "video_id": video_id
        }

    except TranscriptsDisabled:
        return {
            "success": False,
            "transcript": "",
            "error": "This video has captions disabled by the creator.",
            "video_id": video_id
        }
    except NoTranscriptFound:
        return {
            "success": False,
            "transcript": "",
            "error": "No transcript is available for this video.",
            "video_id": video_id
        }
    except VideoUnavailable:
        return {
            "success": False,
            "transcript": "",
            "error": "This video is unavailable (private, deleted, or region-locked).",
            "video_id": video_id
        }
    except Exception as e:
        return {
            "success": False,
            "transcript": "",
            "error": ("YouTube is blocking transcript requests from this server's hosting provider, so video verification is unavailable on the public site. Text claims work normally. Video mode works on a local network, or on a server with a non-cloud IP address, for example through a paid proxy service." if "blocking requests" in str(e) else "Unexpected error: " + str(e)),
            "video_id": video_id
        }


if __name__ == "__main__":
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    result = get_transcript(test_url)

    if result["success"]:
        print("Video ID:", result["video_id"])
        print("Transcript length (characters):", len(result["transcript"]))
        print("First 300 characters:")
        print(result["transcript"][:300])
    else:
        print("Failed:", result["error"])