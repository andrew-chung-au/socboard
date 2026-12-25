"""Requests that arrive with a reassignment leave one owner and a true audit trail (#394).

Each round holds the case row's write lock while the requests arrive (`race`, #194), then releases it.
SQLite and Postgres both run it. In the pairs where either request may go first, the rounds take turns
in giving one of them a head start, so that both orders happen.

The first and the third test fail when the route does not lock the case before it reads the owner.
"""

import time

import pytest
from backend_support import ANALYST_ID, LEAD_ID
from sqlalchemy import insert, select
from test_claim_concurrency import ANALYST, LEAD, claim, close, race
from test_queue_api import add_case, run
from test_transition_api import OTHER_ID, add_other_analyst

from socboard.models import AuditEntry, Case, User

THIRD_ID = 4
NAMES = {
    ANALYST_ID: "Test Analyst (test-analyst)",
    OTHER_ID: "Other Analyst (test-analyst-2)",
    THIRD_ID: "Third Analyst (test-analyst-3)",
}
ROUNDS = 20
HEAD_START = 0.05  # seconds; short enough that both requests are waiting before the lock is released
CLOSED = "Investigating -> Closed (duplicate)"


@pytest.fixture(autouse=True)
def more_analysts(app_database):
    add_other_analyst(app_database)
    run(
        app_database,
        lambda conn: conn.execute(
            insert(User.__table__).values(
                id=THIRD_ID,
                username="test-analyst-3",
                display_name="Third Analyst",
                role="analyst",
                password_hash="not-a-real-hash",
            )
        ),
    )


def reassign_to(case_id, user_id):
    return lambda client: client.post(
        f"/api/cases/{case_id}/reassign", json={"userId": str(user_id)}, headers=LEAD
    )


def later(call):
    def delayed(client):
        time.sleep(HEAD_START)
        return call(client)

    return delayed


def in_turns(round_number, first, second):
    """The two calls, the second one later in odd rounds and the first one later in even rounds."""
    return [first, later(second)] if round_number % 2 else [later(first), second]


def moved(previous, new):
    return (LEAD_ID, "reassigned", f"{NAMES[previous]} -> {NAMES[new]}")


def state(url, case_id):
    """(owner_id, status) and the audit entries as (actor_id, action, detail), oldest first."""

    def work(conn):
        row = conn.execute(select(Case.owner_id, Case.status).where(Case.id == case_id)).one()
        audit = conn.execute(
            select(AuditEntry.actor_id, AuditEntry.action, AuditEntry.detail)
            .where(AuditEntry.case_id == case_id)
            .order_by(AuditEntry.id)
        ).all()
        return tuple(row), [tuple(entry) for entry in audit]

    return run(url, work)


def error(response):
    return response.status_code, response.json()["code"]


def test_two_reassignments_to_different_analysts_are_carried_out_in_turn(real_app, app_database):
    for case_id in range(1, ROUNDS + 1):
        add_case(app_database, case_id, owner_id=ANALYST_ID)
        targets = (OTHER_ID, THIRD_ID)

        responses = race(real_app, app_database, case_id, [reassign_to(case_id, t) for t in targets])

        where = f"round {case_id}"
        assert [r.status_code for r in responses] == [200, 200], where
        assert [r.json()["owner"]["id"] for r in responses] == [str(t) for t in targets], where
        (owner, status), audit = state(app_database, case_id)
        assert status == "New", where
        earlier, last = targets if owner == THIRD_ID else targets[::-1]
        assert owner == last, where
        assert audit == [moved(ANALYST_ID, earlier), moved(earlier, last)], where


def test_two_reassignments_to_the_same_analyst_give_one_entry(real_app, app_database):
    for case_id in range(1, ROUNDS + 1):
        add_case(app_database, case_id, owner_id=ANALYST_ID)

        responses = race(real_app, app_database, case_id, [reassign_to(case_id, OTHER_ID)] * 2)

        where = f"round {case_id}"
        done, refused = sorted(responses, key=lambda r: r.status_code)
        assert done.status_code == 200, where
        assert error(refused) == (409, "same_owner"), where
        assert state(app_database, case_id) == ((OTHER_ID, "New"), [moved(ANALYST_ID, OTHER_ID)]), where


def test_a_reassignment_and_a_close_by_the_owner_leave_one_of_the_two_results(real_app, app_database):
    seen = set()
    for case_id in range(1, ROUNDS + 1):
        add_case(app_database, case_id, status="Investigating", owner_id=ANALYST_ID)
        calls = in_turns(case_id, reassign_to(case_id, OTHER_ID), lambda c, i=case_id: close(c, i, ANALYST))

        reassigned, closed = race(real_app, app_database, case_id, calls)

        where = f"round {case_id}: reassign {reassigned.status_code}, close {closed.status_code}"
        after = state(app_database, case_id)
        if reassigned.status_code == 200:
            assert error(closed) == (403, "forbidden"), where
            assert after == ((OTHER_ID, "Investigating"), [moved(ANALYST_ID, OTHER_ID)]), where
            seen.add("reassign first")
        else:
            assert closed.status_code == 200, where
            assert error(reassigned) == (409, "case_closed"), where
            assert after == ((ANALYST_ID, "Closed"), [(ANALYST_ID, "status_changed", CLOSED)]), where
            seen.add("close first")
    assert seen == {"reassign first", "close first"}


def test_a_reassignment_and_a_claim_leave_one_of_the_two_results(real_app, app_database):
    seen = set()
    for case_id in range(1, ROUNDS + 1):
        add_case(app_database, case_id)
        calls = in_turns(case_id, reassign_to(case_id, OTHER_ID), lambda c, i=case_id: claim(c, i, ANALYST))

        reassigned, claimed = race(real_app, app_database, case_id, calls)

        where = f"round {case_id}: reassign {reassigned.status_code}, claim {claimed.status_code}"
        assert claimed.status_code == 200, where
        after = state(app_database, case_id)
        entry = (ANALYST_ID, "claimed", "Case claimed.")
        if reassigned.status_code == 200:
            assert after == ((OTHER_ID, "New"), [entry, moved(ANALYST_ID, OTHER_ID)]), where
            seen.add("claim first")
        else:
            assert error(reassigned) == (409, "not_claimed"), where
            assert after == ((ANALYST_ID, "New"), [entry]), where
            seen.add("reassign first")
    assert seen == {"claim first", "reassign first"}
