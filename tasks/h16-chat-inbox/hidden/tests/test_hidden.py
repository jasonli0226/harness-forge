from chat import Inbox, Message


def test_threads_by_activity_ignores_arrival_order():
    inbox = Inbox()
    inbox.receive(Message("work", "boss", 500, 1, "standup?"))
    inbox.receive(Message("family", "mum", 1_000, 7, "Dinner at 7?"))
    inbox.receive(Message("family", "dad", 400, 3, "On my way"))
    assert inbox.threads_by_activity() == ["family", "work"]


def test_same_second_ordered_by_sender_then_seq():
    inbox = Inbox()
    inbox.receive(Message("t", "zoe", 100, 2, "z2"))
    inbox.receive(Message("t", "zoe", 100, 1, "z1"))
    inbox.receive(Message("t", "amy", 100, 9, "a9"))
    assert [m.text for m in inbox.transcript("t")] == ["a9", "z1", "z2"]
    assert inbox.preview("t").text == "z2"


def test_duplicate_delivery_after_newer_message():
    inbox = Inbox()
    first = Message("t", "amy", 100, 1, "hi")
    inbox.receive(first)
    inbox.receive(Message("t", "bob", 200, 1, "hey"))
    inbox.receive(first)
    assert inbox.preview("t").text == "hey"
    assert len(inbox.transcript("t")) == 2


def test_activity_ties_by_name():
    inbox = Inbox()
    inbox.receive(Message("b", "x", 300, 1, "later"))
    inbox.receive(Message("a", "x", 300, 1, "same"))
    inbox.receive(Message("c", "x", 100, 1, "old"))
    inbox.receive(Message("b", "x", 50, 2, "much older, synced late"))
    assert inbox.threads_by_activity() == ["a", "b", "c"]
    assert inbox.preview("b").text == "later"


def test_unknown_thread():
    inbox = Inbox()
    assert inbox.preview("nope") is None
    assert inbox.unread("nope", 0) == 0
