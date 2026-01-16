from empathy_engine.emotion import Emotion, detect_emotion


def test_happy():
    r = detect_emotion("This is amazing — I love it!!!")
    assert r.emotion == Emotion.HAPPY
    assert 0.0 <= r.intensity <= 1.0


def test_frustrated():
    r = detect_emotion("This is not working and it's really frustrating!!!")
    assert r.emotion == Emotion.FRUSTRATED
    assert 0.0 <= r.intensity <= 1.0


def test_neutral():
    r = detect_emotion("The meeting is scheduled for 3pm tomorrow.")
    assert r.emotion == Emotion.NEUTRAL
    assert 0.0 <= r.intensity <= 1.0
