"""An inverted index from tokens to documents."""

from collections import Counter, defaultdict

from docsearch.tokens import tokenize


class InvertedIndex:
    """Maps index tokens to the documents that contain them."""

    def __init__(self):
        self._postings = defaultdict(Counter)  # token -> {doc_id: count}
        self.titles = {}

    def add(self, doc_id, title, body):
        """Index a document's title and body (both through tokenize)."""
        self.titles[doc_id] = title
        for token in tokenize(title) + tokenize(body):
            self._postings[token][doc_id] += 1

    def lookup(self, terms):
        """Return {doc_id: score} for documents containing every term.

        `terms` are compared exactly with the index tokens, so they must
        already be tokens (see tokenize). The score is the total number of
        occurrences of the terms in the document. An empty list matches
        nothing.
        """
        if not terms:
            return {}
        docs = set(self._postings.get(terms[0], {}))
        for term in terms[1:]:
            docs &= set(self._postings.get(term, {}))
        return {doc: sum(self._postings[t][doc] for t in terms) for doc in docs}
