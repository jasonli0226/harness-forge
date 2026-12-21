from chat import Inbox, Message


def test_late_sync_does_not_replace_preview():
    inbox = Inbox()
    inbox.receive(Message("family", "mum", 1_000, 7, "Dinner at 7?"))
    inbox.receive(Message("family", "dad", 900, 3, "On my way"))
    assert inbox.preview("family").text == "Dinner at 7?"
