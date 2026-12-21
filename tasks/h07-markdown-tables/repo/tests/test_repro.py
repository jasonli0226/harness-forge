from mdtable import split_row


def test_escaped_pipe_stays_in_cell():
    assert split_row(r"| a \| b | c |") == ["a | b", "c"]
