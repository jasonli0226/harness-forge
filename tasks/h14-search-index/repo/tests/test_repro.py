from docsearch import InvertedIndex, search


def test_capitalised_query():
    index = InvertedIndex()
    index.add(1, "Resetting your Password", "Use the reset link we email you.")
    assert search(index, "Password") == ["Resetting your Password"]
