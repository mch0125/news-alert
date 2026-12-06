from shortlink import shorten

LONG = "https://news.google.com/rss/articles/CBMiVEFV?oc=5"


def test_returns_short_link():
    assert shorten(LONG, fetch=lambda u: "https://is.gd/cPumjA\n") == "https://is.gd/cPumjA"


def test_falls_back_to_original_on_error():
    def boom(u):
        raise OSError("down")
    assert shorten(LONG, fetch=boom) == LONG


def test_falls_back_on_unexpected_response():
    assert shorten(LONG, fetch=lambda u: "Error: rate limit exceeded") == LONG


def test_request_encodes_the_url():
    seen = []
    shorten(LONG, fetch=lambda u: seen.append(u) or "https://is.gd/x")
    assert seen[0].startswith("https://is.gd/create.php?format=simple&url=https%3A%2F%2Fnews.google.com")
