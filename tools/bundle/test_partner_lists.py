"""How partner_lists.py names a difference between a list of the gateway's and one of the replay's."""

from partner_lists import kind


def test_the_kinds_of_a_difference():
    want = [["a", .9, False], ["own", .8, True], ["b", .7, False], ["c", .5, False]]
    shown = [["own", .8, True], ["a", .9, False], ["b", .7, False], ["c", .5, False]]  # the gateway puts a customer's own items first

    def changed(at, *item):
        return [list(item) if n == at else x for n, x in enumerate(shown)]
    assert kind(shown, want) == kind(changed(3, "c", .5004, False), want) == "the same"
    assert kind(changed(3, "c", .51, False), want) == "its items in its places, a score off by 0.001 or more"
    assert kind([shown[0], shown[2], shown[1], shown[3]], want) == "its items in other places"
    assert kind(changed(3, "d", .5004, False), want) == "other items, whose scores are within 0.001 of the tenth's"
    assert kind(changed(3, "d", .6, False), want) == kind(changed(0, "own", .8, False), want) == "other items"
    sellers = [["x", None, False], ["y", None, False]]  # which have no score of the ranker's
    assert kind([["x", 1, False], ["y", .5, False]], sellers) == "the same" and kind([["y", 1, False], ["x", .5, False]], sellers) == "its items in other places"
    assert kind([["x", 1, False], ["z", .5, False]], sellers) == "other items"
