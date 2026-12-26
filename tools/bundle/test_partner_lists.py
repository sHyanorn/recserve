"""How partner_lists.py names a difference between a list of the gateway's and one of the replay's, and between their tables."""

import build
import numpy as np
import scipy.sparse as sp
from partner_lists import cells, kind


def test_the_kinds_of_a_difference():
    want = [["a", .9, False], ["own", .8, True], ["b", .7, False], ["c", .5, False]]
    shown = [["own", .8, True], ["a", .9, False], ["b", .7, False], ["c", .5, False]]  # the gateway puts a customer's own items first

    def changed(at, *item):
        return [list(item) if n == at else x for n, x in enumerate(shown)]
    assert kind(shown, want) == kind(changed(3, "c", .5004, False), want) == "the same"
    assert kind(changed(3, "c", .51, False), want) == "its items in its places, a score off by 0.001 or more"
    assert kind([shown[0], shown[2], shown[1], shown[3]], want) == "its items and scores in other places"
    assert kind([shown[0], shown[2], ["a", .6, False], shown[3]], want) == "its items in other places, and other scores"
    assert kind(changed(3, "d", .5004, False), want) == "other items, whose scores are within 0.001 of the tenth's"
    assert kind(changed(3, "d", .6, False), want) == kind(changed(0, "own", .8, False), want) == "other items"
    sellers = [["x", None, False], ["y", None, False]]  # which have no score of the ranker's
    assert kind([["x", 1, False], ["y", .5, False]], sellers) == "the same" and kind([["y", 1, False], ["x", .5, False]], sellers) == "its items and scores in other places"
    assert kind([["x", 1, False], ["z", .5, False]], sellers) == "other items"


def test_what_two_tables_have_alike():
    """Of the study's rows, which have their items in any order, the partners stand by weight and then by ID."""
    study = sp.csr_matrix(([1., 3, 2, 2, 5], ([1, 1, 2, 2, 3], [3, 2, 4, 1, 1])), shape=(5, 5))
    table = np.zeros((5, 2), build.PARTNER)
    table["id"][1:4], table["weight"][1:4] = [[2, 3], [1, 4], [1, 0]], [[3, 1], [2, 2], [5, 0]]
    assert cells(study, table) == (5, 5, 0, 0)
    table["id"][2] = 4, 3  # which weigh what the study's two do
    assert cells(study, table) == (5, 3, 2, 0)
    table["id"][1, 1], table["weight"][1, 1] = 4, .5
    assert cells(study, table) == (5, 2, 2, .5)
