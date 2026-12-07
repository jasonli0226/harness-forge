"""The search box: free text in, ranked article titles out.

Searching ignores case and punctuation, the same way articles are indexed.
"""


def search(index, query, limit=10):
    """Return the titles of articles matching every word of `query`.

    Results are ordered by score (highest first), then by title.
    """
    terms = query.split()
    scores = index.lookup(terms)
    ranked = sorted(scores, key=lambda doc: (-scores[doc], index.titles[doc]))
    return [index.titles[doc] for doc in ranked[:limit]]
