from settings import loads


def test_quoted_colour_value():
    text = '[theme]\ncolor = "#ff8800"\n'
    assert loads(text)["theme"]["color"] == "#ff8800"
