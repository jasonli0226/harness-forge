from phones import normalize


def test_uk_number():
    assert normalize("+44 20 7946 0958") == "+442079460958"
