import pytest
from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled

import fetch_transcript as app


VIDEO = "aircAruvnKk"


@pytest.mark.parametrize("url", [
    f"https://www.youtube.com/watch?t=20&v={VIDEO}",
    f"https://youtu.be/{VIDEO}?si=abc",
    f"https://m.youtube.com/shorts/{VIDEO}",
    f"https://www.youtube-nocookie.com/embed/{VIDEO}",
    f"https://www.youtube.com/live/{VIDEO}",
])
def test_extract_video_id(url):
    assert app.extract_video_id(url) == VIDEO


@pytest.mark.parametrize("url", [
    "youtube.com/invalid",
    f"https://youtube.com.example.org/watch?v={VIDEO}",
    f"https://youtube.com@example.org/watch?v={VIDEO}",
    f"https://youtube.com/watch?v={VIDEO}&v={VIDEO}",
    "https://youtu.be/short",
    "https://[youtube.com/watch?v=aircAruvnKk",
])
def test_reject_invalid_url(url):
    with pytest.raises(ValueError):
        app.extract_video_id(url)


@pytest.mark.parametrize(("error", "message"), [
    (TranscriptsDisabled(VIDEO), "Les sous-titres de cette vidéo sont désactivés."),
    (NoTranscriptFound(VIDEO, ["fr", "en"], []), "Aucune piste de sous-titres trouvée."),
])
def test_missing_captions(monkeypatch, error, message):
    def unavailable(_video_id):
        raise error

    monkeypatch.setattr(app, "fetch_transcript", unavailable)
    assert app.transcript_result(VIDEO) == {
        "videoId": VIDEO, "transcript": "", "error": message,
    }
